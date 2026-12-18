# CourierTrack

CourierTrack helps dispatchers assign couriers, plan stops and follow deliveries. Couriers can manage their shift and record delivery attempts from a phone. Recipients can track a parcel with its reference without signing in.

## Using the app

Choose **AZ**, **EN** or **RU** on the sign-in page or in the header. The interface starts in English and saves your choice in this browser. Switching languages keeps your current page, filters and tracking reference. CSV headers and status names use the selected language. Names, addresses, notes, codes and UTC timestamps retain their original values.

| View | What you can do |
| --- | --- |
| [Orders](http://localhost:8000/#/orders) | Find and filter orders, open their history, assign a courier and export a CSV. |
| [Dispatch map](http://localhost:8000/#/map) | Save pickup and destination pins, choose a first stop and find the shortest sequence for 2–10 pinned stops on the current page. Distances are straight lines and exclude roads and traffic. |
| [Staff tracking](http://localhost:8000/#/tracking) | Look up a parcel within the workspace or open it from an order and copy a public tracking link. |
| [Public tracking](http://localhost:8000/#/track) | Check the delivery timeline and optionally save up to ten references in this browser. Anyone using the same browser profile can see saved references. |

Signed-in staff also have a notification inbox. Administrators manage staff access. Courier accounts open the mobile delivery view, where location sharing is optional. The separate services deployment adds reports.

## Technology Stack

- **Frontend:** React, TypeScript, Vite, TanStack Query, Leaflet and Nginx
- **Backend:** Python 3.12, FastAPI, Pydantic
- **Database:** PostgreSQL 16
- **ORM:** SQLAlchemy
- **Database migrations:** Alembic
- **Testing:** Pytest
- **Code quality:** Ruff
- **Containerization:** Docker and Docker Compose

## Getting Started

### Prerequisites

- Git
- Docker and Docker Compose
- Make (optional)

### 1. Clone the repository

```bash
git clone https://github.com/MuradHsynv/couriertrack.git
cd couriertrack
```

### 2. Configure environment variables

Copy the example environment file:

```bash
cp .env.example .env
```

Update the PostgreSQL password in `.env` and ensure the password in `DATABASE_URL` matches.

Do not commit `.env` or real credentials to Git.

The example uses `REQUIRE_AUTH=false` for local exercises. Keep this mode on a private machine with test data. To use staff accounts, set `REQUIRE_AUTH=true` before startup. After the first migration, run `docker compose exec api python -m couriertrack.staff_cli bootstrap owner` once and choose a password at the prompt. See [staff access and recovery](docs/progress/staff-sessions.md).

### 3. Start the application

```bash
docker compose up --build
```

Alternatively:

```bash
make up
```

Open [CourierTrack](http://localhost:8000) after the web service is healthy.
Only the frontend binds a host port (loopback, configurable with `WEB_PORT`).
Nginx serves the UI and proxies both existing API paths and the `/api/v1/`
prefix. The API and PostgreSQL are private to the Compose network.
For a database shell run `docker compose exec db psql -U courier couriertrack`
with the configured user and database. Use a separate test database for host tests.

Build independently with `docker compose build frontend` and
`docker compose build api`. The API image contains the migration scripts.
The local source app retains the original FastAPI-served demonstration page.
See [upgrade and recovery notes](docs/progress/separate-docker-images.md).

### 4. Database migrations

CourierTrack uses Alembic for database migrations.

When PostgreSQL is healthy, the one-off Compose service `migrate` runs:

```bash
alembic upgrade head
```

The API starts only after migrations complete successfully. Inspect failures with
`docker compose logs migrate`. Rebuild after changing migration files.

For local development outside Docker, migrations can also be applied manually:

```bash
make migrate
```

Ensure PostgreSQL is running and the database connection is configured correctly before applying migrations.

## Development Commands

| Command | Description |
|---|---|
| `make up` | Build and start Docker services |
| `make down` | Stop and remove Docker services |
| `make reset` | Remove Docker services and volumes |
| `make test` | Run tests with coverage |
| `make lint` | Check linting and formatting |
| `make format` | Apply Ruff fixes and formatting |
| `make migrate` | Apply Alembic migrations |

**Warning:** `make reset` removes Docker volumes and can permanently delete local database data.

## Testing

Run the test suite in a configured Python environment:

```bash
make test
```

This executes:

```bash
pytest --cov=src/couriertrack --cov-report=term-missing
```

Some integration tests require a running PostgreSQL database.

To check the web application with Node.js 24, run the following from the repository root.

```bash
npm --prefix frontend ci
npm --prefix frontend run check
npm --prefix frontend test
```

The browser tests in `frontend/e2e` use Playwright. Run write tests only against a disposable deployment. The [design review](docs/design-review.md) explains the navigation, mobile table and accessibility choices.

## Code Quality

Check code quality:

```bash
make lint
```

Automatically apply formatting and supported fixes:

```bash
make format
```

## Configuration

The `.env.example` file contains the application's configuration variables.

| Variable | Purpose |
|---|---|
| `POSTGRES_USER` | PostgreSQL username |
| `POSTGRES_PASSWORD` | PostgreSQL password |
| `POSTGRES_DB` | Database name |
| `POSTGRES_HOST` | Database hostname |
| `POSTGRES_PORT` | Database port |
| `DATABASE_URL` | SQLAlchemy database connection URL |
| `APP_ENV` | Application environment |
| `APP_VERSION` | Application version |
| `LOG_LEVEL` | Logging level |
| `REQUIRE_AUTH` | Require staff sign-in in local development |
| `WEB_PORT` | Loopback port for the default frontend, normally 8000 |
| `VITE_TILE_URL`, `VITE_TILE_CREDIT` | HTTPS map tile URL and attribution for a custom map provider, configured at build time |
| `MAX_ACTIVE_ORDERS` | Maximum active orders per courier |
| `MAX_ATTEMPTS` | Maximum delivery attempts |

The example configuration sets `MAX_ACTIVE_ORDERS=5` and `MAX_ATTEMPTS=3`.

## Project Structure

```text
couriertrack/
├── frontend/
├── deploy/
├── services/
├── docs/
│   ├── adr/
│   ├── c4/
│   ├── user-stories.md
│   └── gwt-scenarios.md
├── migrations/
├── src/
│   └── couriertrack/
│       ├── couriers/
│       ├── orders/
│       ├── tracking/
│       ├── shared/
│       ├── web/
│       └── main.py
├── tests/
│   ├── unit/
│   ├── integration/
│   └── hard_part/
├── Dockerfile
├── Makefile
├── docker-compose.yml
├── .env.example
└── README.md
```

## Architecture

The default Compose deployment runs a separate web frontend, a modular FastAPI backend and PostgreSQL. The migration job reuses the backend image.

The [optional services deployment](docs/services.md) runs identity, delivery, location, notifications and reporting behind a gateway at [localhost:18133](http://localhost:18133/). Each service uses its own database. This setup requires authentication and starts with separate data and accounts. Switching between deployments does not transfer records or passwords.

The [C4 diagrams](docs/c4/) describe the original architecture. The [services guide](docs/services.md) describes the additional local deployment and its boundaries.

### Docker Desktop names

Docker Desktop groups containers by Compose project. You can set these optional values in the local environment file for each installation. Keep separate files for separate deployments.

| Deployment | Project setting | Example image settings |
| --- | --- | --- |
| Standard | `CT_STANDARD_PROJECT=ct-standard` | `CT_API_IMAGE=couriertrack/api:standard`, `CT_WEB_IMAGE=couriertrack/web:local` |
| Demo | `CT_STANDARD_PROJECT=ct-demo` | `CT_API_IMAGE=couriertrack/api:demo`, `CT_WEB_IMAGE=couriertrack/web:local` |
| Services | `CT_SERVICES_PROJECT=ct-microservices` | `CT_RUNTIME_IMAGE=couriertrack/runtime:microservices`, `CT_WEB_IMAGE=couriertrack/web:microservices`, `CT_GATEWAY_IMAGE=couriertrack/gateway:microservices`, `CT_MAIL_WORKER_IMAGE=couriertrack/mail-worker:microservices` |

Use `docker compose --env-file .env.demo` for a separate demo with `CT_BACKEND_ENV_FILE=.env.demo` and its own `WEB_PORT`. Configure database connection settings in that file too. Use the same image tag across deployments only for identical builds.

For a fresh installation leave `CT_VOLUME_PREFIX` and `CT_EXTERNAL_DATABASES` unset. To rename an existing project, back up its data, stop the old deployment and verify the volume names first. Set `CT_VOLUME_PREFIX` to the former project name and `CT_EXTERNAL_DATABASES=true` to reuse its PostgreSQL volumes. Compose will require those volumes to exist and will leave them intact on reset. Check `docker compose config --volumes` and the actual volume mounts before starting. Never run two database servers against the same volume. Use a clean environment file for independent test projects.

The optional local Mailpit sink accepts `CT_MAILPIT_DATABASE` for a database path inside the container. Back up messages before recreating it. A path inside the container alone does not survive replacement.

## Public Tracking

The public tracking endpoint is designed to return limited parcel information without exposing internal order details.

```http
GET /track/{reference}
```

The response includes the tracking reference, current status, and a timeline of status changes.

## Contributing

Contributors should create a feature branch, open a pull request, and request code review before merging changes into `main`.

Changes should follow the project's architecture decisions, testing requirements, and AI usage documentation practices.
