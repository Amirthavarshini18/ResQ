# ResQ Project Internals

This guide explains the purpose of every project file and folder in simple
terms. It describes the repository as it exists now. Generated caches are
explained separately because their contents change automatically.

## What happens when you run ResQ

The command:

```bash
resq validate --backup examples/demo_backup.sql --baseline examples/demo_baseline.json
```

uses the files and code in this order:

1. `resq/cli.py` reads the command and its options.
2. `resq/config.py` checks the file paths and settings.
3. `resq/reporting/baseline.py` reads expected table row counts, optional
   relationship rules, and optional expected values for selected records.
4. `resq/engine/lifecycle.py` starts a temporary, network-isolated PostgreSQL
   container and mounts the backup file read-only.
5. `resq/databases/postgres.py` restores the backup, counts rows, and reads
   selected record values.
6. `resq/engine/pipeline.py` compares counts, relationships, and selected
   values with the baseline, then removes the temporary container.
7. The reporting files write JSON and Markdown results under `reports/`.

Application smoke tests run in a temporary Docker container on the private
validation network. Real-Docker integration tests are in `tests/integration/`.

## Repository layout

```text
ResQ/
├── .gitignore
├── README.md
├── pyproject.toml
├── .github/
│   └── workflows/
│       └── tests.yml
├── checkpoints/
│   ├── plan-to-tasks.yaml
│   └── spec-to-plan.yaml
├── docs/
│   ├── internals.md
│   ├── plan.md
│   └── research.md
├── examples/
│   ├── demo_backup.sql
│   ├── demo_baseline.json
│   └── demo_smoke.yaml
├── reports/
│   ├── resq-2026-12-03T06-31-59.296575_00-00-ab48d26b.md
│   └── resq-2026-12-03T06-31-59.296575_00-00-b1280a2b.json
├── resq/
│   ├── __init__.py
│   ├── cli.py
│   ├── config.py
│   ├── models.py
│   ├── databases/
│   │   ├── __init__.py
│   │   ├── base.py
│   │   └── postgres.py
│   ├── engine/
│   │   ├── __init__.py
│   │   ├── lifecycle.py
│   │   └── pipeline.py
│   ├── reporting/
│   │   ├── __init__.py
│   │   ├── baseline.py
│   │   ├── file_writer.py
│   │   ├── json_report.py
│   │   └── markdown_report.py
│   └── smoke/
│       ├── __init__.py
│       └── runner.py
└── tests/
    ├── integration/
    │   ├── conftest.py
    │   └── test_docker_restore.py
    └── unit/
        ├── test_baseline.py
        ├── test_config.py
        └── test_pipeline.py
```

## Files in the project root

- **`.gitignore`** — Tells Git to ignore local environments, Python bytecode,
  test caches, build output, package metadata, and generated `reports/`.
- **`README.md`** — The quick introduction to ResQ. It describes what ResQ
  does, how to try the demo, and which features are still planned.
- **`pyproject.toml`** — Python package settings. It sets Python 3.12+ as the
  minimum, lists Docker and YAML dependencies, lists pytest for development,
  creates the `resq` terminal command, and registers the integration-test
  marker.

## `.github/workflows/`

GitHub Actions runs checks automatically when code is pushed or a pull
request is opened.

- **`tests.yml`** — Installs the project, runs unit tests, checks that Docker is
  available, and runs the real-Docker integration tests.

## `checkpoints/`

These YAML files track how the implementation plan covers its requirements
and tasks.

- **`plan-to-tasks.yaml`** — Connects each numbered plan item to the task IDs
  that implement it.
- **`spec-to-plan.yaml`** — Connects each requirement (`REQ-001`, etc.) to the
  plan items that cover it.

## `docs/`

Project documentation. `README.md` stays in the root; the other Markdown guides
are kept here.

- **`internals.md`** — This guide. It explains the current files and folders.
- **`plan.md`** — The implementation plan, requirement map, and task list.
- **`research.md`** — Explains the early technical choices, such as Python,
  Docker, PostgreSQL, JSON baselines, and report formats.

## `examples/`

Small files that let you try ResQ without supplying your own backup.

- **`demo_backup.sql`** — A PostgreSQL SQL backup that creates two tables and
  adds two customers and three orders.
- **`demo_baseline.json`** — Expected row counts (two customers and three
  orders), a rule checking that each order points to an existing customer,
  and the expected name for customer ID 1.
- **`demo_smoke.yaml`** — A PostgreSQL application-container command that reads
  the temporary database and counts customers.

Run them from the repository root with:

```bash
resq validate --backup examples/demo_backup.sql --baseline examples/demo_baseline.json
```

## `reports/`

ResQ creates this folder by default when you run a validation. Each run creates
a Markdown report and a JSON report. New runs get new timestamped filenames;
the example names below are the reports currently in this repository.

- **`resq-2026-12-03T06-31-59.296575_00-00-ab48d26b.md`** — The human-readable
  result from the demo run. It shows PASS, restore duration, expected and actual
  row counts, and cleanup status.
- **`resq-2026-12-03T06-31-59.296575_00-00-b1280a2b.json`** — The same demo
  result in JSON, for programs and scripts to read.

Report files are generated output, not source code. Git ignores this folder.
Use `--output <folder>` if you want to save results somewhere else.

## `resq/`

The Python source code for the ResQ command.

- **`__init__.py`** — Marks `resq` as a Python package and sets its version to
  `0.1.0`.
- **`cli.py`** — Defines `resq validate`, its options, printed results, report
  creation, and exit codes.
- **`config.py`** — Reads command options and optional YAML settings. It checks
  backup and baseline files, supported database type, PostgreSQL image name,
  and report folder. Command-line options override YAML settings.
- **`models.py`** — Defines shared result and error types. `CheckResult`
  represents one check, and `ValidationReport` holds the outcome for a run.

### `resq/databases/`

Code for database-specific restore and query operations.

- **`__init__.py`** — Marks this folder as a Python package.
- **`base.py`** — Defines the common database-adapter actions and the result
  returned from a database command.
- **`postgres.py`** — Restores `.sql` files with `psql`, restores `.dump` files
  with `pg_restore`, counts rows, checks relationships, and reads selected
  record fields.

### `resq/engine/`

Code that runs the test and manages the temporary database.

- **`__init__.py`** — Marks this folder as a Python package.
- **`lifecycle.py`** — Finds or downloads the PostgreSQL Docker image, starts
  an isolated container, mounts the backup read-only, and waits for PostgreSQL
  to finish starting.
- **`pipeline.py`** — Runs the checks in order, compares row counts,
  relationships, and selected record values, records errors and restore time,
  and removes the container after success or failure.

### `resq/reporting/`

Code for reading the expected data and saving the results.

- **`__init__.py`** — Marks this folder as a Python package.
- **`baseline.py`** — Reads the JSON baseline and checks table names, expected
  row counts, relationship rules, and record assertions before Docker starts.
- **`file_writer.py`** — Writes report text to a temporary file first, then
  replaces the final file only after the write succeeds.
- **`json_report.py`** — Saves a machine-readable JSON report.
- **`markdown_report.py`** — Saves a report that is easy for people to read.

### `resq/smoke/`

- **`__init__.py`** — Marks this folder as a Python package.
- **`runner.py`** — Reads smoke-test YAML, pulls or finds the application image,
  starts it on the temporary private network, injects database connection
  variables, captures output and duration, and removes the app container.

## `tests/`

Automated tests. Run unit tests with `python -m pytest -m "not integration"`.
Run the real-Docker tests with `python -m pytest -m integration`.

### `tests/unit/`

Small automated tests that run without starting a real PostgreSQL container.
Run them from the project root with `python -m pytest`.

- **`test_baseline.py`** — Checks that good baseline JSON is accepted and
  malformed table names or counts are rejected.
- **`test_config.py`** — Checks YAML settings, command-line overrides, missing
  backup files, and unknown settings.
- **`test_pipeline.py`** — Uses a fake Docker client to check that a passing
  run succeeds, a row-count mismatch fails, and cleanup is requested.

### `tests/integration/`

These tests need a working Docker Engine and use real temporary PostgreSQL
containers.

- **`conftest.py`** — Checks Docker availability, prepares the PostgreSQL
  image, and provides a helper for checking that test containers were removed.
- **`test_docker_restore.py`** — Runs ResQ against SQL and custom-format
  `.dump` backups. It checks successful restoration, invalid SQL, missing
  tables, row-count mismatches, reports, and container cleanup.

GitHub Actions runs these tests automatically with
`.github/workflows/tests.yml`.

## Generated local files and folders

These are created by Python or development tools, not written as project
source:

- **`.venv/`** — The local Python environment and installed packages.
- **`__pycache__/` and `*.pyc`** — Cached Python bytecode created when code is
  run.
- **`.pytest_cache/`** — Results cached by pytest between test runs.
- **`resq.egg-info/`** — Package metadata created when ResQ is installed in
  editable mode.

Git ignores these generated files and folders.
