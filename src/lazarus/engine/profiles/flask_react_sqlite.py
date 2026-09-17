"""
Target profile: Flask + CORS, React + Vite, SQLite.

`isa.py` says what an instruction is. This file says what a *Category model*
is - which file it lives in, what its columns become, and what rules the model
writing it must obey. Everything technology-specific in the compiler is here,
behind one boundary, so a second profile later is a new file rather than a
rewrite.

The profile deliberately outranks the blueprint. A blueprint carries whatever
stack the proposal happened to name - the Inkwell one says Next.js, Node and
PostgreSQL - but the program being compiled targets Flask, React and SQLite,
and generating half a system against each would produce nothing that runs. So
types are remapped here and every remap is recorded, because an override that
nobody can see is indistinguishable from a bug.
"""

from __future__ import annotations

import re
from typing import NamedTuple

NAME = "flask-react-sqlite"

STACK = {
    "backend": "Flask with Flask-CORS",
    "orm": "SQLAlchemy (declarative)",
    "database": "SQLite",
    "frontend": "React with Vite",
    "routing": "react-router",
    "styling": "plain CSS with design tokens",
}

BACKEND_PORT = 5000
FRONTEND_PORT = 5173
API_PREFIX = "/api"


# ══════════════════════════════════════════════════════════════════════
#  Naming
# ══════════════════════════════════════════════════════════════════════

_CAMEL_BOUNDARY = re.compile(r"(?<=[a-z0-9])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])")


def snake(name: str) -> str:
    """`CategoryRepository` -> `category_repository`."""
    cleaned = re.sub(r"[^A-Za-z0-9]+", "_", str(name)).strip("_")
    return _CAMEL_BOUNDARY.sub("_", cleaned).lower() or "unnamed"


def pascal(name: str) -> str:
    """`admin posts` -> `AdminPosts`. Used for component and page files."""
    parts = re.split(r"[^A-Za-z0-9]+", str(name))
    joined = "".join(p[:1].upper() + p[1:] for p in parts if p)
    return joined or "Unnamed"


def slug(name: str) -> str:
    """`m_auth` -> `auth`. Module ids carry a prefix the file names should not."""
    text = snake(name)
    return re.sub(r"^m_", "", text) or "core"


def kebab(name: str) -> str:
    return snake(name).replace("_", "-")


# ══════════════════════════════════════════════════════════════════════
#  File layout
# ══════════════════════════════════════════════════════════════════════

BACKEND = "backend"
FRONTEND = "frontend"

# Written once during bootstrap and then frozen. Any instruction that tries to
# write these later is rejected by isa.check_protection, which is the whole
# mechanism protecting the look of the site.
TOKENS_FILE = f"{FRONTEND}/src/styles/tokens.css"
UI_CONTRACT_FILE = f"{FRONTEND}/src/ui/contract.md"

# The launcher and the two design files that no layer may rewrite: the
# single copy of the fact, imported by the repair budget and the runtime
# instead of being retyped there.
LAUNCHER_FILE = "serve.py"
PROTECTED_FILES = (LAUNCHER_FILE, TOKENS_FILE, UI_CONTRACT_FILE)


def model_file(class_name: str) -> str:
    return f"{BACKEND}/models/{snake(class_name)}.py"


def repository_file(class_name: str) -> str:
    return f"{BACKEND}/repositories/{snake(class_name)}.py"


def service_file(class_name: str) -> str:
    return f"{BACKEND}/services/{snake(class_name)}.py"


def dto_file(class_name: str) -> str:
    return f"{BACKEND}/schemas/{snake(class_name)}.py"


def util_file(class_name: str) -> str:
    return f"{BACKEND}/utils/{snake(class_name)}.py"


def enums_file() -> str:
    return f"{BACKEND}/enums.py"


def route_file(module_id: str) -> str:
    return f"{BACKEND}/routes/{slug(module_id)}.py"


def route_index_file() -> str:
    """
    Where blueprints are wired to the app.

    A registry file rather than edits to app.py: app.py is written once during
    bootstrap and frozen like every other generated file, so the list of route
    modules needs a home that is written after the routes exist.
    """
    return f"{BACKEND}/routes/__init__.py"


def migration_file(index: int, table: str) -> str:
    """Numbered DDL. The number is the order foreign keys demand, not alphabet."""
    return f"{BACKEND}/migrations/{index:03d}_create_{snake(table)}.sql"


def migration_runner_file() -> str:
    return f"{BACKEND}/migrations/run.py"


def seed_file() -> str:
    return f"{BACKEND}/seed.py"


def middleware_file(name: str) -> str:
    return f"{BACKEND}/middleware/{snake(name)}.py"


def api_client_file(module_id: str) -> str:
    return f"{FRONTEND}/src/api/{kebab(slug(module_id))}.js"


def component_file(name: str) -> str:
    return f"{FRONTEND}/src/components/{pascal(name)}.jsx"


def page_file(name: str) -> str:
    return f"{FRONTEND}/src/pages/{pascal(name)}.jsx"


def admin_page_file(entity: str) -> str:
    return f"{FRONTEND}/src/admin/pages/{pascal(entity)}Admin.jsx"


# ══════════════════════════════════════════════════════════════════════
#  Type remapping
# ══════════════════════════════════════════════════════════════════════

# SQLite has five storage classes and no opinions about the rest, so most of
# this collapses. The entries that matter are the ones that would otherwise
# produce a schema SQLite silently accepts and then behaves oddly around -
# BIGSERIAL, UUID and TIMESTAMP above all.
_SQL_RULES: tuple[tuple[str, str, str], ...] = (
    (r"^BIG ?SERIAL$|^SERIAL$", "INTEGER",
     "SQLite auto-increments an INTEGER PRIMARY KEY; there is no SERIAL"),
    (r"^UUID$", "TEXT", "SQLite has no UUID type; stored as a 36-character string"),
    (r"^TIMESTAMP", "TEXT", "stored as an ISO-8601 string, which sorts correctly"),
    (r"^DATETIME$", "TEXT", "stored as an ISO-8601 string"),
    (r"^DATE$", "TEXT", "stored as YYYY-MM-DD"),
    (r"^TIME", "TEXT", "stored as HH:MM:SS"),
    (r"^BOOL", "INTEGER", "SQLite has no boolean; 0 and 1"),
    (r"^JSONB?$", "TEXT", "serialised JSON; SQLite has no JSON column type"),
    (r"^(NUMERIC|DECIMAL|MONEY)", "NUMERIC", "affinity kept, precision is advisory"),
    (r"^(VARCHAR|CHAR|CITEXT|CHARACTER)", "TEXT", "SQLite ignores string length"),
    (r"^(SMALLINT|INT|INTEGER|BIGINT)$", "INTEGER", ""),
    (r"^(REAL|FLOAT|DOUBLE)", "REAL", ""),
    (r"^BYTEA$", "BLOB", "SQLite spells it BLOB"),
    (r"^TEXT$", "TEXT", ""),
)


class Remap(NamedTuple):
    original: str
    mapped: str
    reason: str

    @property
    def changed(self) -> bool:
        return self.original.strip().upper() != self.mapped


def remap_sql(sql_type: object) -> Remap:
    """
    A blueprint column type as SQLite would have it.

    Unknown types become TEXT rather than raising. A schema is not the place to
    fail a whole compilation, and TEXT is the honest answer for a type SQLite
    has never heard of - the reason string says so out loud.
    """
    original = str(sql_type or "TEXT").strip()
    upper = original.upper()
    for pattern, mapped, reason in _SQL_RULES:
        if re.match(pattern, upper):
            return Remap(original, mapped, reason)
    return Remap(original, "TEXT",
                 f"{original} has no SQLite equivalent; stored as text")


# Blueprint logical types -> SQLAlchemy column types, for the model files.
COLUMN_TYPES = {
    "string": "String",
    "int": "Integer",
    "float": "Float",
    "bool": "Boolean",
    "datetime": "String",   # ISO-8601, to match the schema above
    "date": "String",
    "decimal": "Numeric",
    "uuid": "String",
    "json": "Text",
}


def primary_key_clause(sql_type: object) -> str:
    """
    How this profile spells an auto-incrementing primary key.

    SQLite only auto-increments a column declared exactly `INTEGER PRIMARY KEY`.
    `BIGINT PRIMARY KEY` compiles and then does not auto-increment, which is
    the kind of bug that surfaces on the first insert and nowhere earlier.
    """
    if remap_sql(sql_type).mapped == "INTEGER":
        return "INTEGER PRIMARY KEY AUTOINCREMENT"
    return f"{remap_sql(sql_type).mapped} PRIMARY KEY"


# ══════════════════════════════════════════════════════════════════════
#  Standing rules
# ══════════════════════════════════════════════════════════════════════

# Blocks of prose pasted verbatim into prompts. They carry the conventions a
# model cannot infer from a single file's worth of context - which is most of
# them, since it never sees the other files.

RULES: dict[str, str] = {

"global": """\
Stack: Flask with Flask-CORS on the backend, SQLAlchemy over SQLite, React with
Vite and react-router on the frontend, plain CSS driven by design tokens.
Return one complete file. No commentary before or after it, no markdown fences,
no "rest of the file unchanged" - the file you return replaces the file on disk
in full.
Write only the file you were asked for. If you believe another file needs
changing, say so in a trailing comment inside this file and change nothing else.
Python is 3.11+, formatted plainly, four-space indent, no type-checker pragmas.
JavaScript is ES modules, no TypeScript, no default exports except React
components.""",

"model": """\
Models are SQLAlchemy declarative classes and nothing else.
- Inherit from the Base imported from backend.extensions.
- Set __tablename__ to the exact table name given.
- One Column per column in the schema, same names, same nullability.
- Primary keys are Integer with primary_key=True unless told otherwise.
- Timestamps are String columns holding ISO-8601, because the schema stores
  them that way; do not use DateTime.
- Relationships use relationship() with back_populates, never backref.
- No queries, no validation, no business rules, no to_dict. A model that knows
  how to save itself is the beginning of a system nobody can test.""",

"repository": """\
A repository owns every query for one aggregate and hides SQLAlchemy from
everything above it.
- Constructor takes a session; store it as self.session. Never import a global
  session or open one of its own.
- One method per contract in the blueprint, same name, same parameters.
- Return model instances or plain lists, never Query objects - a Query that
  escapes the repository is a leak that turns into an N+1 later.
- Never commit. The caller owns the transaction boundary.
- Raise NotFoundError from backend.middleware.errors when a lookup by id
  finds nothing; do not return None for a required lookup.""",

"service": """\
A service holds the business rules and calls repositories.
- Constructor takes the repositories it needs, one parameter each. No service
  constructs its own dependencies.
- Every precondition in the contract is checked first and raises before any
  write happens.
- Owns the transaction: commit on success, roll back on failure.
- No Flask imports. A service that knows about request or jsonify cannot be
  called from anywhere but a route, which defeats the point of having it.
- No SQL and no SQLAlchemy query building; that is the repository's job.""",

"dto": """\
A schema converts between models and JSON.
- to_dict(model) -> plain dict of JSON-safe values only.
- from_dict(payload) -> validated fields, raising ValidationError from
  backend.middleware.errors with a field-keyed message dict.
- Never emit a field the blueprint marks private, and never emit a password,
  hash, token or internal id that the API contract does not list.
- Dates go out as ISO-8601 strings, booleans as true/false, decimals as
  numbers.""",

"route": """\
Routes are thin. Their whole job is HTTP.
- One Flask Blueprint per module, named <module>_bp, url_prefix set from the
  paths given.
- Parse and validate input through the schema, call one service method, return
  jsonify(...) with the status code the contract names.
- No SQLAlchemy, no business logic, no try/except around everything - the error
  middleware turns domain exceptions into responses centrally.
- Auth comes from the decorators in backend.middleware.auth. A route marked
  admin in the contract carries @require_admin; one marked authenticated
  carries @require_auth. A public route carries neither, deliberately.""",

"middleware": """\
- errors.py defines the domain exception types and one Flask error handler that
  maps each to a status code and a {"error": {...}} body. Every response the
  API can produce goes through it.
- auth.py provides require_auth and require_admin decorators reading the
  session or token, returning 401 when absent and 403 when present but
  insufficient. The distinction matters; do not collapse it to 401.
- CORS is configured once in the application factory, never per route.""",

"api_client": """\
- One exported async function per endpoint, named for what it does, not for its
  verb: listPosts, createPost, deletePost.
- All requests go through one shared request() helper in this file that sets
  the base URL, JSON headers and credentials, and throws ApiError on a non-2xx
  with the parsed body attached.
- Never build a URL by hand at the call site.
- No React imports here. This file is callable from a test with no DOM.""",

"gui": """\
THE VISUAL CONTRACT - THIS OVERRIDES ANY AESTHETIC PREFERENCE YOU HAVE.

frontend/src/styles/tokens.css and frontend/src/ui/ are frozen. They were
written earlier, everything already built depends on them, and you cannot see
those files' dependents. Changing either breaks pages you will never be shown.

- Never write a raw colour. No #hex, no rgb(), no named colours. Every colour
  is var(--color-...) from the token file.
- Never write a raw spacing, radius, shadow or font size. Use var(--space-...),
  var(--radius-...), var(--shadow-...), var(--font-size-...).
- Never add a CSS framework, a component library, a CSS-in-JS runtime or a
  global reset. The reset already exists.
- Never restyle a base component from outside it. If Button looks wrong in your
  page, you are using the wrong variant, not discovering a missing style.
- Never introduce a new global class name. Page-specific styles are scoped to a
  single root class named for the page.
- Layout is flexbox or grid using the token spacing scale. No magic pixel
  values, no negative margins for alignment.
- If the design needs a token that does not exist, use the closest one that
  does and add a trailing comment saying which token you wanted. Do not add it
  yourself.""",

"component": """\
A component is presentational and testable in isolation.
- Named export, one component per file, props destructured in the signature.
- No data fetching, no api/ imports, no router imports. Data arrives as props;
  events leave as callback props.
- Every base component it uses comes from frontend/src/ui/ and is used exactly
  as the component contract specifies.
- Handles the empty case explicitly. A list component given [] renders an empty
  state, not nothing.""",

"page": """\
A page owns one route and the data behind it.
- Fetches through frontend/src/api/ only, never fetch() directly.
- Renders all four states explicitly: loading, error, empty, and loaded. A page
  that only renders the happy path is not finished.
- Composition only - the visible markup is base components and components from
  frontend/src/components/. A page should contain almost no raw elements
  beyond layout wrappers.
- Document title and the h1 match the screen name in the blueprint.""",

"admin_page": """\
The admin screen is a real screen, not a placeholder, and this is the part
that usually gets skipped. It is not optional here.
- All four operations work: list with paging, create, edit, delete. Delete asks
  for confirmation first.
- The form is generated from the entity's fields, each with a label, the right
  input type, inline validation and a disabled submit while in flight.
- Server-side validation errors are shown against the field that caused them,
  not as one banner.
- Success and failure both produce visible feedback, and the list refreshes
  after a successful write.
- The whole screen sits inside AdminShell and is unreachable without admin
  authentication.
- It obeys the same visual contract as every other screen. An admin panel that
  looks unfinished is an admin panel nobody trusts.""",

"schema": """\
- Plain SQLite DDL. CREATE TABLE IF NOT EXISTS.
- Auto-incrementing keys are exactly `INTEGER PRIMARY KEY AUTOINCREMENT`;
  SQLite does not auto-increment any other spelling.
- Timestamps are TEXT holding ISO-8601. Booleans are INTEGER 0/1.
- Foreign keys are declared with explicit ON DELETE, and PRAGMA foreign_keys is
  assumed on.
- Every unique constraint and index the blueprint names is created here.""",

"util": """\
Shared helpers, value objects and enum modules.
- Pure functions and small immutable classes. No I/O, no session, no Flask, no
  network. Anything that needs one of those belongs in a service.
- Value objects are frozen dataclasses that validate in __post_init__ and
  compare by value.
- Enums subclass str and Enum together, so they serialise to JSON as their
  value without a custom encoder.
- No module-level state. A helper that caches into a global is a bug that only
  shows up under concurrency.""",

"register": """\
This file is the one place that knows which route modules exist.
- Import every blueprint listed and expose register_blueprints(app) that
  registers each one on the application with the url_prefix it declares.
- Nothing else. No routes defined here, no imports the list does not need.
- The list is exhaustive: a module missing here is a module the running site
  does not have, and nothing else will notice.""",

"test": """\
A pytest module for a project that has to be verifiable by whoever receives it.
- One file per backend module, importing the real app through its factory. No
  mocking of the app, the database or the routes: a test that mocks the thing
  under test proves the mock works.
- A module-scoped fixture builds the app in testing mode against a temporary
  SQLite file, and a function-scoped fixture yields `app.test_client()`. The
  database is created and dropped per module so the order tests run in cannot
  change their result.
- One test per endpoint, named for what it asserts: `test_list_posts_returns_200`,
  not `test_1`. Assert the status code the contract declares and the shape of
  the JSON, not its exact bytes.
- Every endpoint with an auth level gets a second test for the unauthenticated
  case, asserting 401 or 403. An endpoint that is supposed to be protected and
  is not is the most expensive bug a generated project can ship.
- No network, no `time.sleep`, no reliance on seed data existing. A test that
  needs a row creates it.
- Plain `assert`. No custom assertion helpers, no base test class.""",

"migration": """\
The migration runner applies the numbered .sql files in this directory in
filename order, inside one transaction, recording applied names in a
schema_migrations table so a second run is a no-op. It never rewrites a
migration and never applies one twice.""",

"seed": """\
Seed data makes an empty install usable and demonstrable.
- Idempotent: running it twice leaves the same rows, not duplicates.
- Enough rows to make every list screen, empty state and paging control
  visible - not one row per table.
- At least one admin account, with the credentials printed once on creation
  and never hard-coded anywhere else.
- Realistic values. Placeholder text in a seed becomes placeholder text in a
  demo.""",

"router": """\
- One route per screen, path taken exactly from the blueprint.
- Lazy-load page components, with a Suspense fallback using the shared Spinner.
- A catch-all 404 route and an error boundary at the root.
- Admin routes are nested under the admin shell and wrapped in the auth guard;
  an unauthenticated visit redirects to the admin login, not to a blank page.""",

"demo_page": """\
A single self-contained static HTML file. Everything -- CSS and JavaScript --
is inline in this one file. No external files, no build step, no framework.

The page is served by the same Flask process that serves the API, so every
API call uses a SAME-ORIGIN RELATIVE URL. Never write an absolute http:// URL
and never write localhost into the page -- the browser must talk to the API
through the same origin that served the page.

Fetch every endpoint that the endpoint read data lists, and render each
result visibly on the page in its own section: JSON shown as readable cards,
not raw text blobs. Show a loading state while each request is in flight and
a visible error message when one fails. Use a dark theme with system fonts
and make the page look genuinely good -- this page is the first thing anyone
sees of the project.""",

"verify": """\
You are checking work, not producing it. Report only what you can point at.
Return a JSON object: {"passed": bool, "findings": [{"severity": "error"|
"warning", "where": "<file or symbol>", "what": "<one sentence>", "fix":
"<one sentence>"}]}.
An empty findings list with passed=false is a contradiction; do not return it.
Do not restate the requirement back as a finding. Only concrete, located
problems count.""",
}


# ══════════════════════════════════════════════════════════════════════
#  Bootstrap
# ══════════════════════════════════════════════════════════════════════


class Step(NamedTuple):
    op: str
    label: str
    file: str
    goal: str
    rules: tuple[str, ...]
    writes_const: tuple[str, ...] = ()
    must_include: tuple[str, ...] = ()
    # What the finished file must contain for the step to count as done. Kept
    # here rather than derived by the compiler because knowing that a Vite
    # config mentions a proxy, and a Flask factory mentions create_app, is
    # exactly the stack knowledge this module exists to hold.
    assertions: tuple[str, ...] = ()
    reads: tuple[str, ...] = ()


# The fixed floor of every project on this profile. Order is meaningful: the
# tokens and the component contract are written before anything that could be
# tempted to invent its own, and frozen the moment they exist.
BOOTSTRAP: tuple[Step, ...] = (
    Step("INIT_REPO", "bootstrap.repo.readme", "README.md",
         "Create the repository README describing the layout, how to run the "
         "backend and the frontend, and the ports each uses.",
         ("global",),
         must_include=("the exact directory tree",
                       "one command to start the backend",
                       "one command to start the frontend",
                       "how to run the migrations and the seed"),
         assertions=()),
    Step("INIT_REPO", "bootstrap.repo.requirements",
         f"{BACKEND}/requirements.txt",
         "Pin the backend dependencies: Flask, Flask-CORS, SQLAlchemy and "
         "whatever authentication and validation the design needs.",
         ("global",),
         must_include=("every import used anywhere in the backend",
                       "exact versions, not ranges"),
         assertions=("Flask", "Flask-Cors", "SQLAlchemy")),
    Step("INIT_BACKEND", "bootstrap.backend.config", f"{BACKEND}/config.py",
         "Write the configuration object: the SQLite file path, the secret "
         "key, the allowed CORS origin and the debug flag, each read from the "
         "environment with a development default.",
         ("global",),
         must_include=("no secret literal in the file",
                       "one Config class, not module-level globals"),
         assertions=("class Config", "os.environ", "SQLITE")),
    Step("INIT_BACKEND", "bootstrap.backend.app", f"{BACKEND}/app.py",
         "Write the Flask application factory: create_app() reading config, "
         "registering CORS, the error handlers and the database session "
         "lifecycle, then calling register_blueprints from backend.routes.",
         ("global", "middleware"),
         must_include=("create_app() factory, not a module-level app",
                       f"CORS restricted to http://localhost:{FRONTEND_PORT}",
                       "a teardown that closes the session",
                       "register_blueprints(app) from backend.routes, which a "
                       "later step writes"),
         assertions=("def create_app", "CORS", "register_blueprints")),
    Step("INIT_DB", "bootstrap.backend.extensions", f"{BACKEND}/extensions.py",
         "Write the SQLAlchemy engine, the declarative Base and the scoped "
         "session every model and repository imports.",
         ("global", "model"),
         must_include=("engine built from the config SQLite path",
                       "PRAGMA foreign_keys=ON on connect, because SQLite "
                       "ignores foreign keys otherwise",
                       "Base and SessionLocal exported"),
         assertions=("create_engine", "Base", "SessionLocal",
                     "foreign_keys")),
    Step("INIT_FRONTEND", "bootstrap.frontend.package",
         f"{FRONTEND}/package.json",
         "Write the frontend manifest: React, react-router, Vite and the dev, "
         "build and preview scripts.",
         ("global",),
         must_include=("no CSS framework and no component library",
                       "exact versions, not ranges"),
         assertions=("react", "react-router", "vite", "\"dev\"")),
    Step("INIT_FRONTEND", "bootstrap.frontend.html", f"{FRONTEND}/index.html",
         "Write the Vite entry HTML: language, viewport, title and the single "
         "root div the app mounts into.",
         ("global",),
         must_include=("lang attribute matching the site language",
                       "a #root div and nothing else in the body"),
         assertions=("<!doctype html", "id=\"root\"", "/src/main.jsx")),
    Step("INIT_FRONTEND", "bootstrap.frontend.vite",
         f"{FRONTEND}/vite.config.js",
         "Write the Vite config: React plugin, dev server port, and a proxy "
         f"from {API_PREFIX} to the Flask backend so the browser sees one origin.",
         ("global",),
         must_include=(f"proxy {API_PREFIX} to http://localhost:{BACKEND_PORT}",
                       f"server port {FRONTEND_PORT}"),
         assertions=("defineConfig", "proxy", str(BACKEND_PORT),
                     str(FRONTEND_PORT))),
    Step("INIT_FRONTEND", "bootstrap.frontend.main",
         f"{FRONTEND}/src/main.jsx",
         "Write the React entry point: import the design tokens, mount the "
         "router into #root inside StrictMode.",
         ("global", "gui"),
         must_include=("imports ./styles/tokens.css first, so every later "
                       "stylesheet can override nothing it should not",
                       "imports the router from ./router.jsx, which a later "
                       "step writes"),
         assertions=("createRoot", "StrictMode", "tokens.css", "router"),
         reads=("const:tokens",)),
    Step("EMIT_TOKENS", "bootstrap.frontend.tokens", TOKENS_FILE,
         "Write the design tokens for the whole site as CSS custom properties "
         "on :root - the complete palette, spacing scale, radii, shadows, type "
         "scale and z-index layers - plus a minimal reset. This file is the "
         "only place a literal colour or size may appear in the project.",
         ("global", "gui"),
         writes_const=("const:tokens",),
         must_include=("a full colour ramp including semantic aliases "
                       "(surface, text, border, primary, danger, success)",
                       "a spacing scale with at least six steps",
                       "a type scale with at least five steps",
                       "focus-visible styling, because keyboard users exist"),
         assertions=(":root", "--color-", "--space-", "--radius-",
                     "--font-size-", "focus-visible")),
    Step("EMIT_UI_CONTRACT", "bootstrap.frontend.contract", UI_CONTRACT_FILE,
         "Write the component contract: for each base component the site "
         "needs, its exact props, variants, sizes and states. This document is "
         "what every later screen is held to, so it must be specific enough "
         "that two people reading it build the same component.",
         ("global", "gui"),
         writes_const=("const:ui_contract",),
         must_include=("Button, Input, Select, Textarea, Checkbox, Modal, "
                       "Table, Card, Badge, Alert, Spinner, EmptyState, "
                       "Pagination at minimum",
                       "every prop typed, with its default",
                       "the disabled, loading, error and focus state of each",
                       "an explicit statement that these props are the whole "
                       "public surface"),
         assertions=(),
         reads=("const:tokens",)),
)

# Files bootstrap promises exist. Later instructions may import them without
# declaring a dependency on anything that builds them.
PROVIDED = tuple(step.file for step in BOOTSTRAP) + (
    f"{BACKEND}/middleware/errors.py",
    f"{BACKEND}/middleware/auth.py",
)

# Base components. They come from the frozen contract, so a screen naming one
# is not asking for a new file to be written.
BASE_COMPONENTS = frozenset({
    "Button", "Input", "Select", "Textarea", "Checkbox", "Radio", "Switch",
    "Modal", "Dialog", "Table", "Card", "Badge", "Alert", "Toast", "Spinner",
    "EmptyState", "Pagination", "Tabs", "Tooltip", "Dropdown", "Avatar",
    "Breadcrumb", "Label", "Field", "Icon", "Link", "Divider", "Skeleton",
})


def describe() -> dict:
    """The profile as it is recorded in a compiled program."""
    return {
        "profile": NAME,
        "stack": dict(STACK),
        "backend_port": BACKEND_PORT,
        "frontend_port": FRONTEND_PORT,
        "api_prefix": API_PREFIX,
        "frozen": [TOKENS_FILE, UI_CONTRACT_FILE],
    }
