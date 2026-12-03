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
    D --> E["Run application tests"]
    E --> F["Create a pass or fail report"]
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

For example:

| Table | Expected rows | Restored rows | Result |
|---|---:|---:|---|
| customers | 1,000 | 1,000 | Pass |
| products | 500 | 500 | Pass |
| orders | 2,000 | 1,800 | Fail |

In this example, 200 orders are missing.

### 5. Test the application

ResQ can run basic application checks against the restored database.

Examples include:

- logging in
- opening a customer page
- retrieving an order
- calling a core application endpoint

These checks are optional and are configured in a smoke-test file.

### 6. Create a report

ResQ creates two report formats:

- **Markdown:** easy for people to read
- **JSON:** easy for scripts and CI systems to process

Every report shows:

- whether restoration succeeded
- restoration time
- data differences
- application test results
- Docker cleanup status
- an overall pass or fail result

## Main features

- Never touches the production database
- Uses temporary Docker containers
- Restores and validates PostgreSQL backups
- Measures restoration time
- Compares real row counts with expected row counts
- Runs optional application smoke tests
- Produces Markdown and JSON reports
- Uses a scriptable command-line interface
- Supports adding database adapters later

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

```bash
resq validate --backup backup.dump --baseline baseline.json --output ./reports
```

The command can also accept:

- `--config <yaml>` for settings
- `--database postgres` to select PostgreSQL

## Install for development

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
resq --help
```

## Project status

ResQ is in early development. The Python package and command-line setup are in place, but backup validation is not implemented yet.

More project documentation:

- [Implementation plan](docs/plan.md)
- [Technical decisions](docs/research.md)
- [Project internals](docs/internals.md)

The next work is to build:

1. the command-line interface
2. PostgreSQL restore support
3. Docker isolation and cleanup
4. data integrity checks
5. application smoke tests
6. JSON and Markdown reports
7. automated tests and documentation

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
