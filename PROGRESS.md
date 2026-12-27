# LLM BenchKit — Progress

Initial state: only the specification kit (docs and reference data) was
provided. The application is built lot by lot, in order, one lot per
session. Status values: To do, In progress, Blocked, Validated offline,
Validated on real hardware.

| Lot | Subject | Status | Evidence or blocker |
|---|---|---|---|
| 00 | Executable scaffold | Validated offline | `make test`: 13 passed; `make lint` clean; cold-start smoke: `/health` 200, home 200 (see journal) |
| 01 | LM Studio inventory | Validated offline | `make test`: 57 passed (13 lot 00 + 44 lot 01); `make lint` clean; fresh migrate to `0002`, `/servers` 200 (see journal) |
| 02 | Datasets and versions | Validated offline | `make test`: 93 passed (57 lots 00/01 + 36 lot 02); `make lint` clean; cold start to `0003`, `/health` and `/datasets` 200, import of `calcul` 201 (see journal) |
| 03 | Deterministic scoring | To do | — |
| 04 | Instrumented inference | To do | — |
| 05 | Durable campaigns | To do | — |
| 06 | Comparison and V1 delivery | To do | — |
| 07 | Scenarios and isolation | To do | — |
| 08 | OpenCode Build | To do | — |
| 09 | Plans and tools | To do | — |
| 10 | Context and matrices | To do | — |
| 11 | Creativity and advanced scoring | To do | — |
| 12 | Stability and full delivery | To do | — |

## Recovery journal

### Lot 00 — Executable scaffold (2026-12-26)

Decisions applied: uv for Python/dependencies/lockfile, Python 3.12 via
uv (3.12.13 detected from Homebrew; system Python untouched), local
`.venv`, product name "LLM BenchKit", English UI and documentation,
dark mode by default, application developed at the repository root.

Changes:

- `pyproject.toml` (uv project, locked in `uv.lock`), `.python-version`.
- `app/core/config.py`: `LLMBENCHKIT_*` settings; loopback-only binding
  by default (non-local host rejected unless explicitly opted in);
  `data/llm-benchkit.db` default database URL.
- `app/db/`: declarative `Base`, SQLite engine factory (WAL, foreign
  keys, `busy_timeout=5000`).
- `app/api/health.py`: `GET /health` and `GET /api/health` (version,
  database, worker `not_started`); 503 with stable JSON when the
  database is unreachable.
- `app/web/`: Jinja home page (empty state, status cards, real links to
  `/health` and `/docs`), accessible dark-by-default layout, responsive
  sidebar, local CSS/JS, HTMX 2.0.4 vendored in `app/web/static/vendor/`.
- `app/core/errors.py`: stable error envelope for API routes.
- Alembic: `alembic.ini`, `migrations/env.py` (URL from settings,
  creates the database parent directory), initial checkpoint `0001`
  (no business tables yet — they arrive with their lots).
- `Makefile`: `help`, `setup`, `migrate`, `test`, `lint`, `dev`.
- `README.md` rewritten in English; MIT `LICENSE` added; `data/` and
  `.DS_Store` added to `.gitignore`.
- Tests: `tests/unit/test_config.py`, `tests/integration/test_health.py`,
  `test_home.py`, `test_migrations.py` (13 tests, offline only).

Verification (real results):

- `make test` → **13 passed**.
- `make lint` → Ruff check and format check clean (scoped to
  `app/`, `tests/`, `migrations/`; `recette/` kit files are reference
  data, not product code).
- Cold start: `rm -rf data && make migrate` → upgrade `-> 0001`,
  `alembic_version` = `0001`; uvicorn on `127.0.0.1:8765` →
  `GET /health` 200 `{"status":"ok","version":"0.1.0","database":"ok","worker":"not_started"}`,
  home 200, vendored HTMX 200.
- Bug found and fixed during verification: `make migrate` failed on a
  fresh checkout because `data/` did not exist; `migrations/env.py`
  now creates the parent directory before connecting.

Remaining / not verified:

- No Playwright browser tests yet (deferred to lot 06, with the first
  full user journey). `pytest-asyncio` is installed and configured.
- No live LM Studio validation (not applicable to lot 00).
- Home page server/dataset shortcuts are intentionally not linked yet:
  they are wired in lots 01/02 so the scaffold has no dead links.
- The `StarletteDeprecationWarning` about `httpx` vs `httpx2` in
  `TestClient` is a dependency-version notice only; revisit when
  refreshing the lockfile.

Next action: lot 01 — LM Studio inventory (`missions/01.md`).

### Lot 01 — LM Studio inventory (2026-12-26)

Changes:

- `app/db/models.py` + migration `0002_inventory`: `machines`,
  `servers` (unique normalised `base_url`, `health`, `last_seen_at`,
  `last_error`), `models` (unique server/model-key/variant triplet,
  `metadata_json`, `available`, `selected_default`), `instances`
  (unique model/remote-id, last observation kept).
- `app/providers/lmstudio.py`: URL normalisation (rejects credentials,
  fragments, API paths, non-HTTP(S)); host guard resolving every
  address on each connection — loopback only by default, private
  networks only with `LLMBENCHKIT_ALLOW_PRIVATE_NETWORKS=true`,
  link-local/metadata always rejected, no redirects, no env proxies,
  connect 5 s / read 10 s; inventory parsing (only `type: llm`
  eligible, `selected_variant` preferred, distinguishable `variants`
  expand to separate rows, otherwise a stable `fp:` fingerprint,
  `loaded_instances` extracted separately).
- `app/services/inventory.py`: `test` (health only, catalogue
  untouched) and `sync` (upsert models/instances, unseen models marked
  unavailable with preferences preserved, never auto-checked, cache
  kept on failure with health recorded); atomic default selection,
  including a `visible_model_ids` scope so saving after a filter keeps
  hidden selections. Upstream errors map to the stable envelope
  (`upstream_auth`, `upstream_network`, `upstream_unavailable`, ...).
- `app/core/secrets.py`: only `secret_ref` is stored; values resolve
  backend-side from `LLMBENCHKIT_SECRET_<reference>`.
- API (`app/api/inventory.py`): `GET/POST /api/machines`,
  `PATCH /api/machines/{id}` (archive; changing `resource_group`
  requires `confirm_new_identity`), `GET/POST/PATCH /api/servers`,
  `POST /api/servers/{id}/test|sync`, `GET /api/servers/{id}/models`,
  `PUT /api/servers/{id}/defaults`. Paginated, stable ordering.
- Web: `/servers` page grouped by machine (server-side rendered,
  filter + Test/Sync/Save selection via `app/web/static/js/servers.js`),
  nav entry, home roadmap now links to `/servers`.
- Tests: `tests/unit/test_url_validation.py`,
  `tests/unit/test_lmstudio_parsing.py` (against the `recette/`
  fixtures as data only), `tests/integration/test_inventory_api.py`,
  `tests/integration/test_servers_page.py` — all offline via
  `httpx.MockTransport`.

Verification (real results):

- `make test` → **57 passed** (44 new lot 01 tests).
- `make lint` → Ruff check and format check clean.
- Cold start: `rm -rf data && make migrate` → upgrades `-> 0001`,
  `0001 -> 0002`; tables `machines`, `servers`, `models`, `instances`
  present; uvicorn → `/health` 200, `/servers` 200,
  `GET /api/machines` returns the paginated empty envelope.
- Recipe checks covered by tests: the two `alpha` targets stay
  distinct, only LLM eligible, filter-then-save preserves hidden
  selections, 401/network failure preserves the cache, a second sync
  duplicates nothing, duplicate URL is 409, API-path URL is 422,
  sentinel secret sent as Bearer and never stored (checked in DB
  bytes and API responses), disabling a server preserves defaults.

Remaining / not verified:

- No live LM Studio server was available: inventory parsing and sync
  are validated against the `recette/` fixtures only. A real-server
  check (variant routing, instance `config`) remains for lot 04.
- `POST .../test` and `.../sync` return 200 synchronously (they
  complete in one request) rather than 202; no polling endpoint
  exists yet.
- Secrets resolve from environment variables only; macOS Keychain
  resolution is deferred.
- Automatic 60 s refresh while the page is displayed is not yet
  implemented (manual Test/Sync only).

Next action: lot 02 — Datasets and versions (`missions/02.md`).

### Lot 02 — Datasets and versions (2026-12-27)

Changes:

- `app/benchmarks/`: pure package contract for file format 1 (spec 5.1).
  Strict JSON parsing (duplicate keys, non-finite constants rejected),
  validation of slug/version/kind, rules (unique ids, positive weights,
  RFC 6901 pointers resolved against every `expected`, absent ≠ `null`),
  `pass_threshold`, output formats and full JSON Schema Draft 2020-12
  validation via the new locked `jsonschema` dependency — remote
  `$ref`/`$id` are rejected before any validator is built, so no remote
  resolution can ever be attempted. Canonical SHA-256 hashes keep the
  *content* hash (cases, resp. benchmark spec + dataset content) apart
  from the *package* hash, so a no-change publication is detected even
  under a new version number. Parsers: JSON, JSONL with native `expected`
  values, CSV with `expected_json` cells; the assistant supplies common
  properties for JSONL/CSV.
- Persistence: migration `0003_datasets` — `datasets` and `benchmarks`
  drafts, immutable `dataset_versions`/`benchmark_versions`, ordered
  `cases`; uniqueness on `(entity, version)` and `(entity, content_hash)`.
  Settings `LLMBENCHKIT_MAX_PACKAGE_BYTES` (10 MiB) and
  `LLMBENCHKIT_MAX_CASES` (10 000); multipart uploads are size-checked
  during form parsing and read in chunks, JSON bodies by Content-Length.
- API (`app/api/datasets.py`): datasets/benchmarks drafts
  (GET/POST/PATCH), `POST .../versions` (validate and publish), and
  `POST /api/packages/validate` (no persistence), `/packages/import`
  (single transaction, never overwrites an existing draft, idempotent
  re-import of identical content, 409 on conflicting content or
  no-change under a new version), `GET /api/packages/{version_id}` export.
- Web: `/datasets` catalogue and import with preview, plus dataset and
  benchmark editors showing references/hashes only in the editor; home
  roadmap now links to `/datasets`. New locked dependency
  `python-multipart` for form parsing.

Verification (real results):

- `make test` → **93 passed** (17 unit package validation/parsing,
  17 integration API, 2 integration pages; 57 from lots 00/01 kept).
- `make lint` → Ruff check and format check clean.
- Cold start: fresh `alembic upgrade head` → `0002 -> 0003`; uvicorn
  (port 8766 — 8765 was already bound by an unrelated pre-existing
  process) → `GET /health` 200, `GET /datasets` 200, import of
  `examples/calcul.json` → 201.
- Recipe checks covered by tests: the four reference packages import
  and yield 12 cases; export/re-import round-trip is idempotent;
  duplicate case id, invalid line, remote schema, size and case limits,
  409 version conflicts, immutability of published versions, draft
  preservation on import, concurrent identical imports (one 201, one
  200, single row) and concurrent same-content publications (one 201,
  one 409). All destructive tests use temporary databases/directories.

Remaining / not verified:

- JSONL/CSV imports accept only the common properties supplied by the
  assistant; rules are not derived from expected values.
- Draft creation validates cases but benchmark drafts are only fully
  validated at publication.
- No Playwright browser journey yet (deferred to lot 06).
- The scoring engine (lot 03) is not implemented; `evaluator_version`
  is frozen at `"1"` on published benchmark versions only.

Next action: lot 03 — Deterministic scoring (`missions/03.md`).