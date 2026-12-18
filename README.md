# ResQ

**A simple backup and disaster recovery test tool**

> Make sure a backup works before it is needed.

## What is ResQ?

ResQ checks whether a database backup can be restored and used.

A backup file is useful only when it:

- opens without errors
- restores completely
- contains the expected data
- works with the application

ResQ tests these things inside temporary Docker containers. It does not connect to or change your production database.

## The problem

Backups can fail silently. A backup file may be:

- damaged
- incomplete
- missing important records
- usable by the database but unusable by the application

Most teams discover these problems only during a real outage. ResQ finds them earlier.

## How ResQ works

```mermaid
flowchart LR
    A["Database backup"] --> B["Start a temporary Docker database"]
    B --> C["Restore the backup"]
    C --> D["Check the restored data"]
    D --> E["Create a pass or fail report"]
```

### 1. Add a backup

Give ResQ a database backup file, such as a `.dump` or `.sql` file.

### 2. Create an isolated database

ResQ starts a temporary database in Docker.

- The real database is not contacted.
- No production data is changed.
- Docker resources are removed after the test.

### 3. Restore the backup

ResQ restores the backup and records how long it takes.

This helps teams check whether restoration is fast enough for their recovery goals.

### 4. Check the data

ResQ compares the restored database with a baseline.

A baseline is a JSON file that lists expected results, such as:

- required tables
- expected row counts
- relationships between records
- expected values for selected records

The baseline file looks like this:

```json
{
  "tables": {
    "customers": 1000,
    "orders": 2000
  },
  "relationships": [
    {
      "table": "orders",
      "column": "customer_id",
      "references_table": "customers",
      "references_column": "id"
    }
  ],
  "records": [
    {
      "table": "customers",
      "key": {
        "id": 1
      },
      "values": {
        "name": "Avery"
      }
    }
  ]
}
```

This relationship rule checks that every non-NULL `orders.customer_id` value
matches an `id` in `customers`. For example, an order for customer `42` fails
if there is no customer with ID `42`. This works even if the database does not
define a foreign-key constraint. The `relationships` list is optional.

The record rule checks the actual name for customer `id` 1. Its `key` fields
identify a row, and its `values` object lists the fields that must match. A
record check fails if the key matches no row, matches more than one row, or
any listed value is different. You can list multiple key fields for a
combined key. The `records` list is also optional.

For example:

| Table | Expected rows | Restored rows | Result |
|---|---:|---:|---|
| customers | 1,000 | 1,000 | Pass |
| products | 500 | 500 | Pass |
| orders | 2,000 | 1,800 | Fail |

In this example, 200 orders are missing.

### 5. Test the application

You can optionally run a command in a temporary Docker container against the
restored database. This lets you check that an application command can start
and use the restored data.

For example, a real application check might:

- logging in
- opening a customer page
- retrieving an order
- calling a core application endpoint

The included demo only checks that PostgreSQL can count customers. It is an
example of connecting to the restored database, not a test of a real
application.

### 6. Create a report

ResQ creates two report formats:

- **Markdown:** easy for people to read
- **JSON:** easy for scripts and CI systems to process

Both reports include:

- overall pass or fail
- backup path and run start time
- each check's result and details
- expected and actual row counts when available
- restore duration and cleanup status
- smoke-test duration when a smoke test ran

## Main features

- Never touches the production database
- Uses temporary Docker containers
- Restores and validates PostgreSQL backups
- Measures restoration time
- Compares real row counts with expected row counts
- Can check that configured record references point to existing rows
- Can compare selected fields with expected values for specific records
- Can run an optional command in an application Docker image
- Produces Markdown and JSON reports
- Uses a scriptable command-line interface
- Has a database-adapter interface for future database support

## Initial database support

The first version supports PostgreSQL.

It supports:

- PostgreSQL `.dump` files
- PostgreSQL `.sql` files

The adapter contract is in `resq/databases/base.py`. An adapter must know how
to restore a backup, count rows, check record relationships, and read selected
record values. PostgreSQL implements this contract in
`resq/databases/postgres.py`. Other databases are not supported yet; adding
one also requires wiring its adapter and settings into the validation
pipeline.

## Requirements

Before using ResQ, install:

- Docker
- Python 3.12 or newer (the project is currently tested with Python 3.13.5)
- PostgreSQL Docker image access
- A database backup file

## Example command

The repository includes a tiny SQL backup and matching baseline you can try:

```bash
resq validate \
  --backup examples/demo_backup.sql \
  --baseline examples/demo_baseline.json
```

To also run an application Docker smoke test:

```bash
resq validate \
  --backup examples/demo_backup.sql \
  --baseline examples/demo_baseline.json \
  --smoke examples/demo_smoke.yaml
```

The smoke YAML contains an application image, command, optional environment
values, and a timeout. ResQ injects `DATABASE_URL`, `PGHOST`, `PGPORT`,
`PGDATABASE`, `PGUSER`, `PGPASSWORD`, and `RESQ_DATABASE_*` variables.

With a smoke test, ResQ starts the restored database and the smoke-test
container on a private temporary network. Without a smoke test, the database
container has no network. In both cases, the backup is mounted read-only and
the temporary resources are removed when the run finishes. Reports go to
`./reports/` by default. The first run may download the PostgreSQL Docker
image.

For your own data, replace the example paths with your PostgreSQL `.sql` or
`.dump` file and a baseline that describes its expected table counts. You can
also add relationship rules and expected field values for important records.
A different PostgreSQL image can be selected with `--postgres-image`.

The command can also accept:

- `--config <yaml>` for settings
- `--database postgres` to select PostgreSQL
- `--postgres-image <image>` to choose a PostgreSQL Docker image
- `--smoke <yaml>` to run an application Docker smoke test

A YAML settings file can contain `backup`, `baseline`, `output`, `database`,
`postgres_image`, and `smoke`. Relative file paths in that file are resolved from the
folder containing the YAML file.

## Configure a smoke test

Pass a YAML file with `--smoke`. It must name a Docker image and a command to
run inside that image:

```yaml
image: my-application:latest
command:
  - python
  - -m
  - my_app.backup_check
environment:
  APP_MODE: validation
timeout_seconds: 60
```

Settings:

- `image` (**required**) is the application or test Docker image.
- `command` (**required**) is either one command string or a list of command
  parts. ResQ does not run it through a shell, so use a list for commands with
  arguments.
- `environment` is an optional map of extra environment variables.
- `timeout_seconds` is an optional positive whole number. It defaults to `60`.

ResQ supplies temporary database connection variables, including
`DATABASE_URL`, the standard `PG*` variables, and `RESQ_DATABASE_*` variables.
The smoke-test container can use them to connect to the restored database;
do not put production connection details in this file. The command succeeds
when it exits with status `0`; a non-zero status fails the validation.

The command may include placeholders such as `{RESQ_DATABASE_HOST}` and
`{RESQ_DATABASE_NAME}`; ResQ fills these in with the temporary database
details. The included [`demo_smoke.yaml`](examples/demo_smoke.yaml) uses
PostgreSQL's `psql` command to count customers. That repeats a simple data
check, so use a command that exercises your own application's important
behavior for a meaningful application smoke test.

## Reports

Each validation run that produces a report writes both formats to the output
folder (default: `./reports/`). Each filename includes the run time and a
unique suffix. Use `--output <folder>` to choose another folder.

The JSON report has `schema_version` (currently `1`), `backup`, `passed`,
`started_at`, `restore_duration_seconds`, `smoke_duration_seconds`,
`cleanup_complete`, and a `checks` list. Each check has a `name`, `passed`,
`message`, `expected`, and `actual`; expected and actual values are `null`
when they do not apply. For relationship checks, `expected` is `0` and
`actual` is the number of records that refer to missing records. For record
checks, `expected` and `actual` contain the selected field values. Durations
are `null` when that step did not run or did not complete.

For example, one check in a JSON report looks like this:

```json
{
  "schema_version": 1,
  "backup": "examples/demo_backup.sql",
  "passed": true,
  "restore_duration_seconds": 1.23,
  "checks": [
    {
      "name": "Table: customers",
      "passed": true,
      "message": "Row count matches.",
      "expected": 2,
      "actual": 2
    }
  ],
  "cleanup_complete": true,
  "started_at": "2026-12-18T09:00:00+00:00",
  "smoke_duration_seconds": null
}
```

The Markdown report shows the same run summary and a table of checks, with
expected and actual values where available. Both reports are written through
a temporary file and replaced into place only after writing succeeds.

The command-line exit codes are:

- `0`: all validation checks passed and cleanup completed
- `1`: a validation check failed
- `2`: configuration, input, or report-writing error

## Install for development

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
resq --help
```

## Run tests

Run the unit tests without Docker:

```bash
python -m pytest -m "not integration"
```

Run the integration tests against a real Docker Engine and PostgreSQL:

```bash
python -m pytest -m integration
```

The integration tests need Docker running. They test SQL and `.dump` restores,
invalid backups, missing tables, row-count mismatches, application smoke tests,
and container cleanup.

## Project status

ResQ is in early development. It can restore PostgreSQL `.sql` and `.dump`
backups in a temporary Docker container, compare table row counts and
configured record relationships and field values with a JSON baseline, run
optional application Docker smoke tests, and create JSON and Markdown
reports. Additional database support is not implemented yet.

The smoke-test feature runs a command from a Docker image; ResQ does not
include a sample application or automatically test a web page. The command
must perform the application check you care about.

More project documentation:

- [Implementation plan](docs/plan.md)
- [Technical decisions](docs/research.md)
- [Project internals](docs/internals.md)

Possible future work includes:

1. deeper data integrity checks
2. database adapters beyond PostgreSQL

## Safety

ResQ is designed so that validation happens only inside temporary, disposable containers.

ResQ must:

- never accept or use a production database connection
- never expose the production database to the test container
- remove containers and networks after success or failure
- clearly report every check and failure

## Contributing

Contributions and feedback are welcome.

1. Fork the repository.
2. Create a feature branch.
3. Make and test your changes.
4. Open a pull request.
