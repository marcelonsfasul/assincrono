# Repository Guidelines

## Project Structure & Module Organization
- Code lives under `project/`, bootstrapped by `project/manage.py`.
- Apps: `accounts/` (auth), `scripts/` (script lifecycle), `queues/` (RQ dashboards), `api/` (ingestion), `core/` (dashboard shell).
- Templates: feature templates inside each app; shared templates in `templates/`.
- Tests sit alongside features (e.g., `project/scripts/tests.py`).
- Static assets collect into `staticfiles/` after `collectstatic`.

## Build, Test, and Development Commands
- Rebuild + start services: `docker-compose up --build -d` (nginx, web, worker, redis, postgres).
- Migrations: `docker-compose run --rm web python manage.py migrate`.
- Run dev server (inside Py3.11 venv): `python manage.py runserver 0.0.0.0:8000`.
- One-off worker: `docker-compose run --rm worker python manage.py rqworker high default low --with-scheduler`.
- Tests (all): `docker-compose run --rm web python manage.py test`.
- Tests (targeted): `python manage.py test scripts.tests`.
- Collect static: `docker-compose run --rm web python manage.py collectstatic --noinput`.

## Coding Style & Naming Conventions
- Follow PEP 8; 4-space indentation; add explicit type hints in new code.
- Use `snake_case` for modules, functions, and fields; `PascalCase` for classes.
- Keep business logic in models/services; views should orchestrate only.
- Place new RQ jobs in the owning app’s `jobs.py` to keep tasks discoverable.

## Testing Guidelines
- Use Django `TestCase`. Name tests `test_should_<expected>` and cover success and failure paths.
- Prefer focused, fast tests; avoid external dependencies in unit tests.
- Add regression tests when changing jobs or management commands.

## Commit & Pull Request Guidelines
- Conventional Commits (e.g., `feat: add script approval`, `fix: handle missing token`).
- Group related work; reference tracker IDs in commit bodies when relevant.
- PRs must describe the problem, solution, test evidence, and deployment notes (queues, API contracts, migrations).

## Security & Configuration Tips
- Do not commit secrets; load from `.env` as in `setup.md`.
- Before merging, confirm volume-backed folders remain declared in `docker-compose.yml`: `postgres_data`, `redis_data`, `static_volume`.
- When queue behavior shifts, document required Redis passwords or API tokens in PR notes.

