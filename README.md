# LLM BenchKit

A local web application to compare LLM models and machines on
reproducible benchmarks. Models run on the LM Studio servers you
register; every campaign, score and export is stored locally. No cloud,
no telemetry, no network calls in the test suite.

> Status: **V1, lot 00 (executable scaffold)**. The application starts,
> serves a dark-by-default home page and a health probe. Servers,
> datasets, scoring and campaigns arrive in lots 01–06. See
> [`PROGRESS.md`](PROGRESS.md) for the live status and
> [`specs/`](specs/) for the full specification.

## Prerequisites

- [uv](https://docs.astral.sh/uv/) (manages Python and dependencies).
  Python 3.12 is selected automatically by uv; the system Python is
  never modified.

## Quick start

```sh
make setup    # create the local .venv (Python 3.12) and install locked deps
make migrate  # create/upgrade the local SQLite database
make dev      # serve http://127.0.0.1:8765
```

Then open <http://127.0.0.1:8765>. Useful endpoints:

| URL | Purpose |
| --- | --- |
| `/` | Home page (empty state until lot 01) |
| `/health` | JSON health probe: version, database, worker |
| `/docs` | OpenAPI / Swagger UI |
| `/openapi.json` | Machine-readable API description |

## Configuration

All settings use the `LLMBENCHKIT_` prefix and default to a safe local
setup. The server refuses a non-loopback host unless explicitly opted in.

| Variable | Default | Purpose |
| --- | --- | --- |
| `LLMBENCHKIT_HOST` | `127.0.0.1` | Bind address |
| `LLMBENCHKIT_PORT` | `8765` | Port |
| `LLMBENCHKIT_DATA_DIR` | `data/` | Local data directory (git-ignored) |
| `LLMBENCHKIT_DATABASE_URL` | `sqlite:///<data_dir>/llm-benchkit.db` | Database URL |
| `LLMBENCHKIT_DEBUG` | `false` | Debug / auto-reload |
| `LLMBENCHKIT_ALLOW_NON_LOCAL` | `false` | Allow a non-loopback bind |

## Development

```sh
make test   # offline pytest suite (no network access)
make lint   # ruff check + format check
make setup  # refresh the .venv from uv.lock
```

Dependencies are locked in `uv.lock`; add or upgrade them with
`uv add` / `uv add --group dev` and commit the updated lockfile.

## Layout

```text
app/          application code (see specs/05-technique.md §9.1)
  main.py     app factory, lifespan, error handlers
  api/        JSON routes (health for now)
  web/        Jinja templates, CSS, JS, vendored HTMX (local only)
  core/       configuration, error envelope
  db/         engine factory (SQLite WAL, foreign keys, busy timeout)
migrations/   Alembic migrations (0001: initial checkpoint)
tests/        unit/ and integration/ — offline only
specs/        specification, split by topic (source of truth)
missions/     one build brief per lot (00–12)
examples/     reference benchmark packages
recette/      reference fixtures and oracles (never used as product logic)
data/         local runtime data — git-ignored
```

## Design decisions (lot 00)

- Dark theme by default, with a light-mode toggle persisted in
  `localStorage`; responsive layout collapsing the sidebar below 768 px.
- Home page shows only real actions (health, API docs) and a roadmap;
  server/dataset shortcuts are wired in lots 01/02 rather than dead links.
- `GET /health` returns `503` with a stable JSON payload when the
  database is unreachable instead of crashing.
- No business tables yet: the initial migration establishes the chain
  only. Tables arrive with their lots.

## License

MIT — see [`LICENSE`](LICENSE).