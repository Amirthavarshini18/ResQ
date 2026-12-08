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

The baseline file looks like this:

```json
{
  "tables": {
    "customers": 1000,
    "orders": 2000
  }
}
```

For example:

| Table | Expected rows | Restored rows | Result |
|---|---:|---:|---|
| customers | 1,000 | 1,000 | Pass |
| products | 500 | 500 | Pass |
| orders | 2,000 | 1,800 | Fail |

In this example, 200 orders are missing.

### 5. Test the application

Application checks are planned, but are not available yet.

Examples include:

- logging in
- opening a customer page
- retrieving an order
- calling a core application endpoint

Planned checks include login, opening customer records, and retrieving orders.

### 6. Create a report

ResQ creates two report formats:

- **Markdown:** easy for people to read
- **JSON:** easy for scripts and CI systems to process

Every report shows:

- whether restoration succeeded
- restoration time
- data differences
- Docker cleanup status
- an overall pass or fail result
- application test results once smoke tests are added

## Main features

- Never touches the production database
- Uses temporary Docker containers
- Restores and validates PostgreSQL backups
- Measures restoration time
- Compares real row counts with expected row counts
- Produces Markdown and JSON reports
- Uses a scriptable command-line interface
- Supports adding database adapters later
- Application smoke tests are planned but not available yet

## Initial database support

The first version supports PostgreSQL.

It supports:

- PostgreSQL `.dump` files
- PostgreSQL `.sql` files

Other databases can be added later through a database adapter.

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

ResQ starts a PostgreSQL container with no network access, mounts the backup
read-only, checks the table row counts, removes the temporary container, and
writes JSON and Markdown reports to `./reports/`. The first run may download
the PostgreSQL Docker image.

For your own data, replace the example paths with your PostgreSQL `.sql` or
`.dump` file and a baseline that describes its expected table counts. A
different PostgreSQL image can be selected with `--postgres-image`.

The command can also accept:

- `--config <yaml>` for settings
- `--database postgres` to select PostgreSQL
- `--postgres-image <image>` to choose a PostgreSQL Docker image
- `--smoke <yaml>` to run an application Docker smoke test

A YAML settings file can contain `backup`, `baseline`, `output`, `database`,
`postgres_image`, and `smoke`. Relative file paths in that file are resolved from the
folder containing the YAML file.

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
backups in a temporary Docker container, compare table row counts with a JSON
baseline, run optional application Docker smoke tests, and create JSON and
Markdown reports. Additional database support is not implemented yet.

More project documentation:

- [Implementation plan](docs/plan.md)
- [Technical decisions](docs/research.md)
- [Project internals](docs/internals.md)

The next work is to build:

1. application smoke tests
2. deeper data integrity checks
3. database adapters beyond PostgreSQL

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
