"""The guard: the only barrier between an agent's SQL and a role that can write (P3 decision 6).

`check(sql, policy)` parses the statement with sqlglot in the Snowflake dialect, walks the tree,
and returns the SQL regenerated from the checked tree, which is the only SQL the server runs.
Anything it can't prove safe raises `Refused` with a one-line reason.

What passes: exactly one SELECT, or a UNION of SELECTs, with at most one trailing `;`, that reads
only tables named `<queryable_prefix>…`, unqualified or qualified with exactly the policy's
database and schema (CTE names are resolved first, by scope). When the policy lists tables
(`columns`), only those.

Names resolve the way Snowflake resolves them: an unquoted name is upper-cased, a quoted one keeps
its exact case. Names in a policy are unquoted names. Protected column names are the exception:
they are refused in any case, quoted or not, so the guard fails closed.

What is refused, wherever it appears in the tree:
- writes, commands, `select … into`, and anything sqlglot can only parse as a command;
- table functions (`table(…)`, `lateral flatten(…)`), stages (`@…`), `identifier(…)`, and
  positional or session references (`$1`, `$x`);
- sequence references (`….nextval`, `….currval`), which advance or read a sequence;
- `system$…` and qualified function calls, functions sqlglot doesn't know that are not listed as
  Snowflake built-ins below (they could be user-defined), and the identity functions;
- protected columns by name (personal and contact always, pay too when `fallback` is on);
- any `*` other than `count(*)` when a table the statement reads has a protected column, or has
  columns the policy doesn't know.

Anything the guard can't check (an unexpected error while walking the tree) is refused too.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from typing import Any

import sqlglot
from sqlglot import exp
from sqlglot.errors import SqlglotError

DIALECT = "snowflake"

ALWAYS_PROTECTED = frozenset({"personal", "contact"})
FALLBACK_PROTECTED = frozenset({"personal", "contact", "pay"})

# Functions that say who or where the session is, or what it ran before. Refused by name.
IDENTITY_FUNCTIONS = frozenset(
    {
        "all_user_names",
        "current_account",
        "current_account_name",
        "current_available_roles",
        "current_client",
        "current_ip_address",
        "current_organization_name",
        "current_organization_user",
        "current_region",
        "current_role",
        "current_role_type",
        "current_secondary_roles",
        "current_session",
        "current_statement",
        "current_transaction",
        "current_user",
        "current_warehouse",
        "get_ddl",
        "invoker_role",
        "invoker_share",
        "is_application_role_in_session",
        "is_database_role_in_session",
        "is_role_in_session",
        "last_query_id",
        "last_transaction",
    }
)

# Snowflake built-ins that sqlglot may parse as an unknown ("anonymous") function. An unknown
# name not on this list is refused: it could be a user-defined function, and a SQL UDF can read
# any table its owner can. Unqualified built-in names always resolve to the built-in.
KNOWN_BUILTINS = frozenset(
    """
    abs acos add_months any_value approx_count_distinct approx_percentile approx_top_k
    array_agg array_construct array_contains array_size array_slice array_to_string arrayagg
    asin atan atan2 avg bitand bitor bitxor bool_and bool_or booland_agg boolor_agg cbrt ceil
    ceiling charindex coalesce concat concat_ws contains convert_timezone corr cos count count_if
    covar_pop covar_samp cume_dist date_from_parts date_part date_trunc dateadd datediff
    datefromparts day dayname dayofmonth dayofweek dayofweekiso dayofyear decode degrees
    dense_rank div0 div0null editdistance endswith equal_null exp extract first_value floor get
    get_path greatest hash haversine hour iff ifnull ilike initcap insert is_null_value kurtosis
    lag last_day last_value lead least left len length listagg ln log lower lpad ltrim max
    max_by md5 median min min_by minute mod mode month monthname months_between next_day
    nth_value ntile nullif nullifzero nvl nvl2 object_construct object_construct_keep_null
    object_keys parse_json percent_rank percentile_cont percentile_disc pi position pow power
    previous_day quarter radians random rank ratio_to_report regexp_count regexp_instr
    regexp_like regexp_replace regexp_substr regr_avgx regr_avgy regr_count regr_intercept
    regr_r2 regr_slope repeat replace reverse right round row_number rpad rtrim second sign sin
    skew split split_part sqrt square startswith stddev stddev_pop stddev_samp strtok substr
    substring sum sysdate tan time_slice timeadd timediff timestamp_from_parts timestampadd
    timestampdiff to_array to_boolean to_char to_date to_decimal to_double to_json to_number
    to_numeric to_object to_time to_timestamp to_timestamp_ltz to_timestamp_ntz to_timestamp_tz
    to_varchar to_variant translate trim trunc truncate try_cast try_parse_json try_to_boolean
    try_to_date try_to_decimal try_to_double try_to_number try_to_numeric try_to_time
    try_to_timestamp uniform upper var_pop var_samp variance week weekiso weekofyear width_bucket
    year yearofweek yearofweekiso zeroifnull
    """.split()
)
BUILTINS_RESOLVED = frozenset(name.upper() for name in KNOWN_BUILTINS)


class Refused(Exception):
    """The statement is not allowed. `reason` says why, in one line."""

    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


def _lower_keys(mapping: Mapping[str, Any]) -> dict[str, Any]:
    return {str(k).lower(): v for k, v in mapping.items()}


@dataclass(frozen=True)
class Policy:
    """What one call of `check` allows.

    `protected` maps a column name to its privacy (`personal`, `contact` or `pay`); `columns` maps
    a table name to its column names, so `*` can be checked. `fallback=True` also refuses pay
    columns (the `run_sql` tool). Table, database and schema names are unquoted names (compared
    in upper case, as Snowflake does); protected names are refused in any case. When `columns`
    is not empty, only the tables it lists can be read.
    """

    database: str
    schema: str
    queryable_prefix: str = "mart_"
    protected: Mapping[str, str] = field(default_factory=dict)
    columns: Mapping[str, Iterable[str]] = field(default_factory=dict)
    fallback: bool = False

    @classmethod
    def from_layer(cls, layer: Any, fallback: bool) -> Policy:
        """The policy for a layer: its warehouse settings, every table with its columns, and every
        column whose privacy isn't `none`. The layer may be the parsed model or the plain YAML
        mapping."""
        warehouse = _get(layer, "warehouse")
        protected: dict[str, str] = {}
        columns: dict[str, list[str]] = {}
        for table in _get(layer, "tables") or []:
            names = []
            for column in _get(table, "columns") or []:
                name = str(_get(column, "name")).lower()
                names.append(name)
                privacy = str(_value(_get(column, "privacy") or "none")).lower()
                if privacy == "none":
                    continue
                # A name protected in two tables keeps the stricter class.
                if protected.get(name) in ALWAYS_PROTECTED:
                    continue
                protected[name] = privacy
            columns[str(_get(table, "name")).lower()] = names
        return cls(
            database=str(_get(warehouse, "database")),
            schema=str(_get(warehouse, "schema")),
            queryable_prefix=str(_get(warehouse, "queryable_prefix") or "mart_"),
            protected=protected,
            columns=columns,
            fallback=fallback,
        )

    def protected_names(self) -> frozenset[str]:
        """Column names this policy refuses."""
        classes = FALLBACK_PROTECTED if self.fallback else ALWAYS_PROTECTED
        return frozenset(
            name for name, privacy in _lower_keys(self.protected).items() if privacy in classes
        )


def _get(obj: Any, key: str) -> Any:
    if isinstance(obj, Mapping):
        return obj.get(key)
    return getattr(obj, key, None)


def _value(obj: Any) -> Any:
    """An enum's value, or the object itself."""
    return getattr(obj, "value", obj)


def check(sql: str, policy: Policy) -> str:
    """The SQL to run, regenerated from the checked tree, or `Refused` with the reason."""
    if not isinstance(sql, str) or not sql.strip():
        raise Refused("empty statement")
    try:
        tree = _parse_one(sql)
        _check_shape(tree)
        protected = policy.protected_names()
        tables = _check_tables(tree, policy)
        _check_functions(tree)
        _check_names(tree, protected)
        _check_stars(tree, tables, policy, protected)
        return tree.sql(dialect=DIALECT, comments=False)
    except Refused:
        raise
    except Exception:
        # Fail closed: what the guard can't check doesn't run.
        raise Refused("the statement could not be checked") from None


def _resolve(name: exp.Identifier | str) -> str:
    """A name as Snowflake resolves it: unquoted upper-cased, quoted kept as written. A plain
    string (a name from the policy) counts as unquoted."""
    if isinstance(name, exp.Identifier):
        text = str(name.this)
        return text if name.quoted else text.upper()
    return str(name).upper()


def _parse_one(sql: str) -> exp.Expression:
    try:
        statements = sqlglot.parse(sql, read=DIALECT)
    except SqlglotError as error:
        first = str(error).strip().splitlines()[0] if str(error).strip() else "parse error"
        raise Refused(f"the statement does not parse: {first[:200]}") from None
    # sqlglot drops one trailing `;`; a second one leaves an empty statement, which is refused.
    if len(statements) != 1 or statements[0] is None:
        raise Refused("exactly one statement is allowed")
    return statements[0]


def _check_shape(tree: exp.Expression) -> None:
    def query(node: exp.Expression) -> bool:
        if isinstance(node, exp.Select):
            return True
        if isinstance(node, exp.Union):
            return query(node.this) and query(node.expression)
        if isinstance(node, exp.Subquery):
            return query(node.this)
        return False

    if not isinstance(tree, exp.Select | exp.Union) or not query(tree):
        raise Refused("only a SELECT, or a UNION of SELECTs, is allowed")
    for node in tree.walk():
        if isinstance(node, exp.Into):
            raise Refused("SELECT … INTO is not allowed")
        if isinstance(node, exp.DML | exp.DDL | exp.Command):
            raise Refused("only a SELECT, or a UNION of SELECTs, is allowed")
        if isinstance(node, exp.With) and node.args.get("udfs"):
            raise Refused("functions defined in WITH are not allowed")


def _with_of(node: exp.Expression) -> exp.With | None:
    found = node.args.get("with_") or node.args.get("with")
    return found if isinstance(found, exp.With) else None


def _cte_in_scope(table: exp.Table) -> bool:
    """Whether an unqualified table name refers to a CTE visible where it is used."""
    if table.args.get("db") is not None or table.args.get("catalog") is not None:
        return False
    name = _resolve(table.this)
    grandchild: exp.Expression | None = None
    child: exp.Expression = table
    parent = table.parent
    while parent is not None:
        with_ = _with_of(parent)
        if with_ is not None:
            ctes = list(with_.expressions)
            visible = ctes
            if child is with_:
                # Inside the WITH: a CTE sees the ones before it (and itself, if recursive).
                index = next((i for i, c in enumerate(ctes) if c is grandchild), len(ctes))
                visible = ctes[: index + 1] if with_.args.get("recursive") else ctes[:index]
            if any(_cte_name(c) == name for c in visible):
                return True
        grandchild, child, parent = child, parent, parent.parent
    return False


def _cte_name(cte: exp.Expression) -> str | None:
    alias = cte.args.get("alias")
    ident = alias.this if isinstance(alias, exp.TableAlias) else None
    return _resolve(ident) if isinstance(ident, exp.Identifier) else None


def _check_tables(tree: exp.Expression, policy: Policy) -> set[str]:
    """Check every table read; return the resolved names of the real (non-CTE) tables."""
    database, schema = _resolve(policy.database), _resolve(policy.schema)
    prefix = _resolve(policy.queryable_prefix)
    listed = {_resolve(t) for t in policy.columns}
    where = f"{policy.database}.{policy.schema}"
    real: set[str] = set()
    for node in tree.walk():
        if isinstance(node, exp.TableFromRows | exp.Lateral | exp.Unnest | exp.Explode):
            raise Refused("table functions are not allowed")
        if isinstance(node, exp.DynamicIdentifier):
            raise Refused("IDENTIFIER() is not allowed")
        if isinstance(node, exp.Parameter | exp.Placeholder):
            raise Refused("positional, session and bind references ($1, $x, ?) are not allowed")
        if not isinstance(node, exp.Table):
            continue
        if not isinstance(node.this, exp.Identifier):
            raise Refused(f"only plain table names can be read, not {node.sql(DIALECT)[:80]}")
        if _cte_in_scope(node):
            continue
        name = _resolve(node.this)
        for part, wanted in ((node.args.get("catalog"), database), (node.args.get("db"), schema)):
            if part is None:
                continue
            if not isinstance(part, exp.Identifier) or _resolve(part) != wanted:
                raise Refused(f"only tables in {where} can be read")
        if not name.startswith(prefix):
            raise Refused(f"only {policy.queryable_prefix} tables can be read, not {name}")
        if listed and name not in listed:
            raise Refused(f"{name} is not a table in the layer")
        real.add(name)
    return real


def _function_name(node: exp.Func) -> str:
    if isinstance(node, exp.Anonymous):
        return str(node.name).lower()
    return node.sql_name().lower()


def _check_functions(tree: exp.Expression) -> None:
    for node in tree.walk():
        if isinstance(node, exp.Dot) and isinstance(node.expression, exp.Func):
            raise Refused("qualified function calls are not allowed")
        if not isinstance(node, exp.Func):
            continue
        name = _function_name(node)
        if "$" in name:
            raise Refused(f"{name}() is not allowed")
        if name in IDENTITY_FUNCTIONS or isinstance(
            node, exp.CurrentUser | exp.CurrentRole | exp.CurrentAccount
        ):
            raise Refused(f"{name}() is not allowed")
        if isinstance(node, exp.Anonymous):
            # A quoted name keeps its case, so `"hash"(…)` could name a UDF, not HASH.
            ident = node.this
            resolved = _resolve(ident) if isinstance(ident, exp.Identifier) else name.upper()
            if resolved not in BUILTINS_RESOLVED:
                raise Refused(f"unknown function {name}() is not allowed")


SEQUENCE_PARTS = frozenset({"nextval", "currval"})


def _check_names(tree: exp.Expression, protected: frozenset[str]) -> None:
    """Protected columns and sequence references, by name in any case, quoted or not."""
    for node in tree.walk():
        if isinstance(node, exp.Identifier | exp.Var):
            name = str(node.this).lower()
            if name in SEQUENCE_PARTS:
                raise Refused("sequence references (nextval, currval) are not allowed")
            if name in protected:
                raise Refused(f"column {name} is protected")


def _check_stars(
    tree: exp.Expression, tables: set[str], policy: Policy, protected: frozenset[str]
) -> None:
    stars = [
        node
        for node in tree.walk()
        if isinstance(node, exp.Star)
        and not (isinstance(node.parent, exp.Count) and node.parent.this is node)
    ]
    if not stars or not protected:
        return
    known = {_resolve(t): {str(c).lower() for c in cols} for t, cols in policy.columns.items()}
    for table in sorted(tables):
        if table not in known:
            raise Refused(f"* is not allowed over {table}: its columns are not known")
        hidden = sorted(known[table] & protected)
        if hidden:
            raise Refused(f"* is not allowed over {table}: it has protected columns")
