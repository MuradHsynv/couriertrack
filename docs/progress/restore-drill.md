# codex/restore-drill

Stream a custom-format PostgreSQL dump into an isolated, temporary instance and fail if the restore, schema revision, core counts or latest order statuses disagree. Rehearse recovery during Compose CI after creating a sample order.

A successful backup command alone cannot demonstrate that a database can be restored.

## Run a drill

From a checkout with the same Compose definition, run
`python tests/restore_drill.py --project your-test-project`. Pass the project
name explicitly. The source must be a trusted, quiet database with the standard
Compose database credentials. Pause fixture writers during the comparison.
A failed comparison must be investigated before upgrading. The tool never runs
a restore on the source. The target has no published ports, network or host
mounts and uses a 512 MiB memory filesystem. Increase the limit for a larger
controlled rehearsal. The check compares the schema revision, totals and order
status consistency. It does not compare every field.

Based on #30. Requires Python 3.12+, Docker Compose and PostgreSQL 16 Alpine. Intended for a quiet, small test database. It creates no retained backups and does not test encrypted off-site storage.

Before deployment, arrange encrypted backups with retention, restricted access
and an independent restore environment. Test recovery from those actual backups
and measure data loss and downtime against agreed recovery objectives.
Keep restored notification workers disabled to prevent duplicate sends.

## Verification

Restored the combined revision 007 demo database with 17 orders, 8 couriers and 55 events in 2.1 seconds. All five summary validation tests passed. No original project data was changed.

Codex assisted Ayaz on the test, workflow and documentation. Independent review pending.

## Для защиты

Проверка создаёт временную базу без сети, восстанавливает туда копию и сверяет количество заказов, курьеров и событий. Последний статус каждого заказа должен совпасть с его историей.
