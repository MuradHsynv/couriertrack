# CourierTrack

CourierTrack is a parcel delivery management and tracking application built with Python, FastAPI, and PostgreSQL.

The project supports courier management, order management, delivery status tracking, and public parcel tracking.

## Technology Stack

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
| `MAX_ACTIVE_ORDERS` | Maximum active orders per courier |
| `MAX_ATTEMPTS` | Maximum delivery attempts |

The example configuration sets `MAX_ACTIVE_ORDERS=5` and `MAX_ATTEMPTS=3`.

## Project Structure

```text
couriertrack/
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

CourierTrack follows a modular monolith architecture with separated domain modules and port-based interfaces.

The main modules cover courier operations, order management, tracking, and shared infrastructure.

C4 system context and container diagrams are documented in `docs/c4/` (PR #17).

## Public Tracking

The public tracking endpoint is designed to return limited parcel information without exposing internal order details.

```http
GET /track/{reference}
```

The response includes the tracking reference, current status, and a timeline of status changes.

## Contributing

Contributors should create a feature branch, open a pull request, and request code review before merging changes into `main`.

Changes should follow the project's architecture decisions, testing requirements, and AI usage documentation practices.
