# Local service deployment

This opt-in Compose project starts with new databases. The regular Compose
stack and the original semester demo remain available separately. Do not
reuse a production volume. This profile uses loopback HTTP, development
cookies and mandatory authentication. It is intended for private testing.

## Start

Run from the root with Docker Compose and Python 3.12+. On the first run only,
generate local credentials. Keep the ignored file private and backed up.

```text
python deploy/services/init.py
docker compose --env-file .env.services -f docker-compose.services.yml build frontend gateway delivery
docker compose --env-file .env.services -f docker-compose.services.yml up --no-build -d --wait
docker compose --env-file .env.services -f docker-compose.services.yml exec identity python -m couriertrack.staff_cli bootstrap owner
```

Open http://localhost:18133/ and sign in. Only bootstrap once. Run the same
CLI with `reset owner` for operator-assisted recovery. Use the same Compose
file and environment on subsequent starts. Add `--profile mail` before the
Compose command and build `mail-worker` as well for the optional development
sink at http://localhost:18134. Run `down` with the same options to stop.
Do not remove volumes or regenerate secrets on an existing deployment.

## Present a week of Baku deliveries

On a local development stack, run these from the repository root after startup.
Preview rolls back the inserts, though PostgreSQL sequence numbers can advance.

```text
python deploy/services/presentation.py --preview
python deploy/services/presentation.py --apply
```

This adds 48 fictional orders, eight couriers, pickup and drop-off pins, and
six prior daily snapshots. Open Reports for today's totals. Search for
`CT-BAK` in Orders to isolate the examples. Try these in order before editing.

| Where | What to show |
| --- | --- |
| Orders | Assign `CT-BAK235` to an available courier. |
| Dispatch map | Open Plan stop sequence for the ten active examples. Filter by courier if other orders take the count above ten. |
| Orders | Open `CT-BAK239` to see the failure note and retry action. |
| [Public tracking](http://localhost:18133/#/track?ref=CT-BAK252) | Show the failed attempt, return to transit and eventual delivery without signing in. |

Pins are approximate, with no simulated live GPS. The latest update for each
of the 12 recent examples goes to the development outbox. Use only the local
mail sink for this demo. No staff accounts or sign-in settings change.

The examples persist in the local database across restarts. Repeating the
command preserves edits and skips existing snapshots. If reporting was down,
rerun after recovery to fill missing days. The loader checks the development
environment and service database names. It never runs during normal startup.

## Boundaries

| Component | Routes and responsibilities | Owned state |
| --- | --- | --- |
| Gateway | Browser entry point, version aliases, public lookup limits and private path denial | None |
| Frontend | React assets behind the gateway | None |
| Identity | /auth, login limits, current sessions, staff provisioning | Staff and session database |
| Delivery | Orders, couriers, stop pins, dispatch queries, customer tracking | Delivery database and transactional event outbox |
| Location | /shifts and /operations/locations | Current shift and last sample database |
| Notifications | /notifications and private event consumption | Read receipt database |
| Reporting | /reports/orders and /reports/history | Daily observations database |

Each Python service runs in its own process using the same runtime image.
Build delivery once to supply that image. Updating shared code requires
rebuilding it and recreating affected containers. The migration job uses
the original delivery migration chain, including unused compatibility tables.
Other stores initialize from SQL on fresh volumes only. Add versioned upgrade
scripts before changing those schemas. Credentials are separate for every
store. No API reads another service's tables. Internal calls use a private
shared bearer key or the signed-in user's session. Only the gateway and the
optional local mailbox publish host ports.

Location checks account and courier eligibility at use time. A maintenance
process reconciles expired sessions and samples every minute. Outages can
delay cleanup. The inbox joins the private event feed with its own read marks.
Large unread searches may scan multiple pages. The email worker polls durable
delivery jobs and only sends to Mailpit. The mail profile is optional.
Reports store the latest observed all-time totals for each Baku date, refreshed
when requested. Missing dates mean no observation was made.

## Verification and limits

With a disposable project set CT_DISPOSABLE_DB=yes, CT_AUTH_TEST_LOGIN and
CT_AUTH_TEST_PASSWORD in the test process only. Run
`python tests/services_smoke.py` and use the secure Playwright scenarios in
the frontend against CT_TEST_URL=http://127.0.0.1:18133. The regression suite
for the original application expects REQUIRE_AUTH=false in the test process.

The deployment has no migration of existing customers or accounts, no real
mail delivery, and no public TLS listener. Before live deployment provision
service-specific credentials, encrypted transport, per-service database roles
with least privilege, independently versioned images and schemas, coordinated
backups, monitoring and a verified migration and rollback plan.

Codex assisted Ayaz with this service series and its verification. Review the
identity, location, notifications and reporting changes before the gateway.
