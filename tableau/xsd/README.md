# Tableau's workbook schema

The XSD the generated workbook is validated against (ADR-015). It is vendored by the lead and never changed. The build never fetches a schema over the network.

| File | What | Source |
| --- | --- | --- |
| `2026_3/twb_2026.3.0.xsd` | Tableau's official workbook schema for 2026.3, the release of our Tableau Cloud site (2026.3.4) | [tableau/tableau-document-schemas](https://github.com/tableau/tableau-document-schemas), `schemas/2026_3/`, published 2026-10-30, Apache License 2.0 |
| `user_stub.xsd` | A stub for the namespace `http://www.tableausoftware.com/xml/user`, which the official schema imports without a location and the repository doesn't ship | written by the lead |

SHA-256 of `2026_3/twb_2026.3.0.xsd`, checked by `tests/tableau/test_p4_build.py`:

```text
0379da3a9c6e2d035be5112aad0d08b0c9d0476ef36917189a31ae4f7e76eac1
```

The generated workbook declares version 26.3, matching this schema, as Tableau's schema README asks. `LICENSE.txt` is upstream's licence (Apache 2.0), which goes with the copy.
