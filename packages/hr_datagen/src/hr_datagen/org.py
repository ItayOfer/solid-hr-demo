"""Parcelo's organisation as the generator builds it: the job catalogue, how each department is
laid out in teams, who each department head reports to, and the fictional names and places.

The scenario (spec/scenario.yml) fixes the sites, departments and story; everything here is the
generator's own choice, inside the spec's columns (docs/phases/P2.md, P2-T2).
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Job:
    job_id: str
    title: str
    family: str
    level: int
    pay_basis: str  # hourly or salaried
    pay: int  # 2023 midpoint: cents per hour for hourly jobs, cents per year for salaried jobs


def _jobs() -> dict[str, Job]:
    rows = [
        # executive office
        ("chief_executive_officer", "Chief executive officer", "executive", 6, "s", 30000000),
        ("chief_operating_officer", "Chief operating officer", "executive", 5, "s", 23000000),
        ("chief_financial_officer", "Chief financial officer", "executive", 5, "s", 22500000),
        ("chief_technology_officer", "Chief technology officer", "executive", 5, "s", 23500000),
        ("chief_people_officer", "Chief people officer", "executive", 5, "s", 20500000),
        ("chief_commercial_officer", "Chief commercial officer", "executive", 5, "s", 22000000),
        # technology
        ("software_engineer_1", "Software engineer", "technology", 1, "s", 9500000),
        ("software_engineer_2", "Software engineer II", "technology", 2, "s", 11800000),
        ("software_engineer_3", "Senior software engineer", "technology", 3, "s", 14200000),
        ("engineering_manager_4", "Engineering manager", "technology", 4, "s", 16000000),
        ("head_of_technology_5", "Head of technology", "technology", 5, "s", 18500000),
        # AI and automation: bands set so the people who move in from support, operations and
        # technology land near them (support agents with about a 12% raise).
        (
            "ai_operations_specialist_1",
            "AI operations specialist",
            "ai_automation",
            1,
            "s",
            5200000,
        ),
        ("ai_automation_engineer_2", "AI automation engineer", "ai_automation", 2, "s", 8000000),
        ("senior_ai_engineer_3", "Senior AI engineer", "ai_automation", 3, "s", 12800000),
        ("head_of_ai_automation_5", "Head of AI and automation", "ai_automation", 5, "s", 17000000),
        # finance
        ("finance_analyst_1", "Finance analyst", "finance", 1, "s", 6400000),
        ("finance_analyst_2", "Senior finance analyst", "finance", 2, "s", 8000000),
        ("finance_lead_3", "Finance lead", "finance", 3, "s", 9600000),
        ("finance_manager_4", "Finance manager", "finance", 4, "s", 11200000),
        ("head_of_finance_5", "Head of finance", "finance", 5, "s", 15000000),
        # people (HR)
        ("people_coordinator_1", "People coordinator", "people", 1, "s", 5400000),
        ("people_partner_2", "People partner", "people", 2, "s", 7000000),
        ("senior_people_partner_3", "Senior people partner", "people", 3, "s", 8500000),
        ("head_of_people_5", "Head of people", "people", 5, "s", 14000000),
        # sales and partnerships
        ("account_executive_1", "Account executive", "sales", 1, "s", 6000000),
        ("account_executive_2", "Senior account executive", "sales", 2, "s", 7800000),
        ("key_account_manager_3", "Key account manager", "sales", 3, "s", 9500000),
        ("sales_manager_4", "Sales manager", "sales", 4, "s", 11500000),
        ("head_of_sales_5", "Head of sales and partnerships", "sales", 5, "s", 16000000),
        # operations management (head office)
        ("operations_analyst_1", "Operations analyst", "operations", 1, "s", 6200000),
        ("operations_analyst_2", "Senior operations analyst", "operations", 2, "s", 7800000),
        ("operations_planning_lead_3", "Operations planning lead", "operations", 3, "s", 9200000),
        ("head_of_operations_5", "Head of operations", "operations", 5, "s", 16500000),
        # fulfilment centres (North and South)
        ("fulfilment_associate_1", "Fulfilment associate", "fulfilment", 1, "h", 1850),
        ("fulfilment_associate_2", "Senior fulfilment associate", "fulfilment", 2, "h", 2075),
        ("fulfilment_associate_3", "Lead fulfilment associate", "fulfilment", 3, "h", 2325),
        ("shift_manager_4", "Shift manager", "fulfilment", 4, "s", 7200000),
        ("fulfilment_manager_5", "Fulfilment department manager", "fulfilment", 5, "s", 9800000),
        # customer support
        ("support_agent_1", "Customer support agent", "support", 1, "s", 4100000),
        ("support_agent_2", "Senior customer support agent", "support", 2, "s", 4600000),
        ("support_agent_3", "Customer support specialist", "support", 3, "s", 5200000),
        ("support_team_lead_4", "Support team lead", "support", 4, "s", 6100000),
        ("head_of_support_5", "Head of customer support", "support", 5, "s", 10500000),
    ]
    basis = {"h": "hourly", "s": "salaried"}
    return {r[0]: Job(r[0], r[1], r[2], r[3], basis[r[4]], r[5]) for r in rows}


JOBS = _jobs()

FAMILY = {
    "executive": "executive",
    "technology": "technology",
    "ai_automation": "ai_automation",
    "finance": "finance",
    "people": "people",
    "sales": "sales",
    "operations": "operations",
    "north_receiving": "fulfilment",
    "north_picking": "fulfilment",
    "north_shipping": "fulfilment",
    "south_receiving": "fulfilment",
    "south_picking": "fulfilment",
    "south_shipping": "fulfilment",
    "customer_support": "support",
}

# Teams per department: with more than one, each team has its own manager (the family's level-4
# job) and the head manages the team managers; with one, the head manages everyone directly.
TEAMS = {
    "technology": 4,
    "ai_automation": 1,
    "finance": 2,
    "people": 1,
    "sales": 3,
    "operations": 1,
    "north_receiving": 2,
    "north_picking": 4,
    "north_shipping": 2,
    "south_receiving": 2,
    "south_picking": 4,
    "south_shipping": 2,
    "customer_support": 8,
}

# The executive each department head reports to (the fulfilment departments report to the head
# of operations, as their parent department in the scenario says).
CHIEFS = {
    "coo": "chief_operating_officer",
    "cfo": "chief_financial_officer",
    "cto": "chief_technology_officer",
    "cpo": "chief_people_officer",
    "cco": "chief_commercial_officer",
}
HEAD_REPORTS_TO = {
    "technology": "cto",
    "ai_automation": "cto",
    "finance": "cfo",
    "people": "cpo",
    "sales": "cco",
    "customer_support": "cco",
    "operations": "coo",
    "north_receiving": "operations",
    "north_picking": "operations",
    "north_shipping": "operations",
    "south_receiving": "operations",
    "south_picking": "operations",
    "south_shipping": "operations",
}


def job_at(family: str, level: int) -> Job | None:
    for job in JOBS.values():
        if job.family == family and job.level == level:
            return job
    return None


def head_job(dept: str) -> Job:
    job = job_at(FAMILY[dept], 5)
    assert job is not None
    return job


def manager_job(dept: str) -> Job:
    job = job_at(FAMILY[dept], 4)
    assert job is not None, dept
    return job


# --- Fictional places --------------------------------------------------------------------------

CITIES = {
    "head_office": "Corvella",
    "north": "Brenhollow",
    "south": "Sallowmere",
    "support": "Quintford",
}
# Telephone area codes per site; every number is +1-AAA-555-01NN, the range reserved for fiction.
AREA_CODES = {
    "head_office": ("274", "358"),
    "north": ("461", "529"),
    "south": ("637", "748"),
    "support": ("852", "963"),
}
STREETS = (
    "Amberline",
    "Thistlewick",
    "Copperfen",
    "Larchmere",
    "Wrenfield",
    "Moss Hollow",
    "Quillon",
    "Saltbrook",
    "Hazelrig",
    "Fernwater",
    "Brindle",
    "Oakhallow",
    "Marrowby",
    "Cinderleaf",
    "Pebblecross",
    "Willowmarsh",
    "Kestrelby",
    "Juniper Rise",
    "Lanternfield",
    "Gorsebank",
    "Ashcombe",
    "Driftwood",
    "Bramblegate",
    "Ivywell",
    "Foxmere",
    "Stillwater",
    "Harrowdene",
    "Redfern",
    "Sparrowgate",
    "Mistlebrook",
)
STREET_TYPES = ("Street", "Avenue", "Lane", "Road", "Way", "Court", "Drive", "Place")

FIRST_NAMES_FEMALE = (
    "Aaliyah",
    "Abigail",
    "Adaeze",
    "Aisha",
    "Alejandra",
    "Amara",
    "Amelia",
    "Ana",
    "Anita",
    "Beatriz",
    "Bianca",
    "Camila",
    "Carmen",
    "Chloe",
    "Claire",
    "Daniela",
    "Deja",
    "Elena",
    "Emily",
    "Esperanza",
    "Fatima",
    "Gabriela",
    "Grace",
    "Hana",
    "Imani",
    "Ingrid",
    "Isabel",
    "Jasmine",
    "Jia",
    "Julia",
    "Kayla",
    "Keisha",
    "Laila",
    "Laura",
    "Leah",
    "Lucia",
    "Mai",
    "Maria",
    "Maya",
    "Mei",
    "Mia",
    "Nadia",
    "Naomi",
    "Nia",
    "Nora",
    "Olivia",
    "Paola",
    "Priya",
    "Rachel",
    "Rosa",
    "Sara",
    "Sofia",
    "Tamika",
    "Tanvi",
    "Valeria",
    "Vanessa",
    "Yasmin",
    "Zoe",
)
FIRST_NAMES_MALE = (
    "Aaron",
    "Abdul",
    "Adrian",
    "Ahmed",
    "Alejandro",
    "Andre",
    "Anthony",
    "Arjun",
    "Ben",
    "Brandon",
    "Carlos",
    "Chen",
    "Chris",
    "Daniel",
    "Darnell",
    "David",
    "Diego",
    "Dmitri",
    "Elijah",
    "Emeka",
    "Ethan",
    "Felipe",
    "Gabriel",
    "Hiro",
    "Ibrahim",
    "Isaac",
    "Jamal",
    "James",
    "Javier",
    "Jin",
    "Jose",
    "Juan",
    "Kenji",
    "Kwame",
    "Liam",
    "Luis",
    "Malik",
    "Marco",
    "Mateo",
    "Michael",
    "Mohammed",
    "Nathan",
    "Omar",
    "Pedro",
    "Rahul",
    "Ravi",
    "Samuel",
    "Santiago",
    "Tariq",
    "Thomas",
    "Tyrone",
    "Victor",
    "Wei",
    "William",
    "Xavier",
    "Yusuf",
)
FIRST_NAMES_OTHER = ("Alex", "Jordan", "Riley", "Sam", "Taylor", "Morgan", "Casey", "Quinn")
LAST_NAMES = (
    "Abara",
    "Acosta",
    "Adeyemi",
    "Aguilar",
    "Ahmed",
    "Alvarez",
    "Anderson",
    "Baker",
    "Banerjee",
    "Barnes",
    "Bell",
    "Brooks",
    "Brown",
    "Bui",
    "Campbell",
    "Carter",
    "Castillo",
    "Chavez",
    "Chen",
    "Clark",
    "Coleman",
    "Collins",
    "Cruz",
    "Davis",
    "Diaz",
    "Dubois",
    "Edwards",
    "Evans",
    "Flores",
    "Foster",
    "Garcia",
    "Gomez",
    "Gonzalez",
    "Gray",
    "Green",
    "Gupta",
    "Gutierrez",
    "Hall",
    "Harris",
    "Hernandez",
    "Hill",
    "Huang",
    "Hughes",
    "Ibrahim",
    "Jackson",
    "James",
    "Jenkins",
    "Johnson",
    "Jones",
    "Kaur",
    "Kelly",
    "Khan",
    "Kim",
    "King",
    "Kowalski",
    "Kumar",
    "Le",
    "Lee",
    "Lewis",
    "Li",
    "Lin",
    "Lopez",
    "Martin",
    "Martinez",
    "Mendoza",
    "Miller",
    "Mitchell",
    "Moore",
    "Morales",
    "Morgan",
    "Murphy",
    "Nguyen",
    "Novak",
    "Okafor",
    "Okoye",
    "Oliveira",
    "O'Brien",
    "O'Connor",
    "Ortiz",
    "Osei",
    "Park",
    "Parker",
    "Patel",
    "Perez",
    "Peterson",
    "Phillips",
    "Price",
    "Ramirez",
    "Ramos",
    "Reddy",
    "Reyes",
    "Richardson",
    "Rivera",
    "Roberts",
    "Robinson",
    "Rodriguez",
    "Rogers",
    "Ross",
    "Russell",
    "Sanchez",
    "Sanders",
    "Santos",
    "Scott",
    "Shah",
    "Silva",
    "Singh",
    "Smith",
    "Stewart",
    "Sullivan",
    "Tanaka",
    "Taylor",
    "Thomas",
    "Thompson",
    "Torres",
    "Tran",
    "Turner",
    "Vargas",
    "Walker",
    "Wang",
    "Ward",
    "Washington",
    "Watson",
    "White",
    "Williams",
    "Wilson",
    "Wong",
    "Wright",
    "Wu",
    "Yamamoto",
    "Yang",
    "Young",
    "Zhang",
)
