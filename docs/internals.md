# ResQ Project Internals

This guide explains what the folders and files in ResQ are for, in simple terms.
It describes the project as it exists now. Some features are still planned.

## How the command works today

When you run `resq validate`, ResQ:

1. Reads command-line options and an optional YAML settings file.
2. Checks the backup and baseline files and reads expected table counts.
3. Starts a network-isolated PostgreSQL Docker container and mounts the backup
   read-only.
4. Restores the backup, compares expected row counts, and removes the
   temporary container.
5. Writes JSON and Markdown reports.

Application smoke tests and Docker integration tests are not implemented yet.

## Project files and folders

```text
ResQ/
├── README.md
├── docs/
│   ├── internals.md
│   ├── plan.md
│   └── research.md
├── pyproject.toml
├── .gitignore
├── checkpoints/
├── resq/
│   ├── __init__.py
│   ├── cli.py
│   ├── config.py
│   ├── models.py
│   ├── databases/
│   ├── engine/
│   ├── reporting/
│   └── smoke/
├── tests/
│   └── unit/
│       ├── test_config.py
│       ├── test_baseline.py
│       └── test_pipeline.py
└── examples/
    ├── demo_backup.sql
    └── demo_baseline.json
```

### Top-level files

- **`README.md`** — Introduces ResQ, explains the goal, lists requirements, and
  shows how the command is expected to be used.
- **`docs/internals.md`** — This guide. It explains the purpose of the project
  files and folders.
- **`docs/plan.md`** — The step-by-step development plan, with requirements and
  tasks. Completed setup tasks are checked off here.
- **`docs/research.md`** — Records the early technical choices, such as
  starting with Python and PostgreSQL.
- **`pyproject.toml`** — Python project settings. It names the project,
  lists its dependencies, says Python 3.12 or newer is required, and creates
  the `resq` command when the package is installed.
- **`.gitignore`** — Tells Git to leave local virtual environments, caches, and
  generated Python files out of version control.
- **`examples/demo_backup.sql`** — A small PostgreSQL backup to try ResQ with.
- **`examples/demo_baseline.json`** — Expected row counts for the demo backup.
- **`reports/`** — Created when ResQ runs; contains JSON and Markdown results.

### `checkpoints/`

These YAML files track whether the plan covers the requirements and whether
each planned item has tasks.

- **`spec-to-plan.yaml`** — Connects each requirement to the plan items that
  address it.
- **`plan-to-tasks.yaml`** — Connects each plan item to its implementation
  tasks.

### `resq/`

This is the Python code for ResQ.

- **`__init__.py`** — Marks this folder as the `resq` Python package and stores
  the current package version.
- **`cli.py`** — Defines the `resq` command and its `validate` subcommand. It
  reads options, starts validation, writes reports, and returns a success or
  failure code.
- **`config.py`** — Reads command options and optional YAML settings. It checks
  that required input files exist, accepts only supported settings, and checks
  the output path and PostgreSQL image name. Command-line values take priority
  over values in the YAML file.
- **`models.py`** — Holds shared data types for validation results and clear
  errors for invalid input.

#### `resq/databases/`

Holds code for working with a specific database.

- **`__init__.py`** — Marks the folder as a Python package.
- **`base.py`** — Describes the common actions a database adapter must provide.
- **`postgres.py`** — Restores PostgreSQL backups and reads table row counts.

#### `resq/engine/`

Runs the validation steps and manages the temporary database container.

- **`__init__.py`** — Marks the folder as a Python package.
- **`pipeline.py`** — Restores the backup, checks expected row counts, and
  tracks the overall result.
- **`lifecycle.py`** — Finds the PostgreSQL image, starts the isolated
  container, waits for it, and supports cleanup.

#### `resq/reporting/`

Reads the expected row counts and creates the result reports.

- **`__init__.py`** — Marks the folder as a Python package.
- **`baseline.py`** — Reads and checks the JSON table-count list before Docker
  starts.
- **`json_report.py`** — Saves the result as JSON.
- **`markdown_report.py`** — Saves a human-readable report.

#### `resq/smoke/`

Reserved for optional checks that test whether an application works with the
restored database. Smoke-test execution has not been added yet.

- **`__init__.py`** — Marks the folder as a Python package.

### `tests/`

Automated checks for ResQ. Run them from the project root with:

```bash
python -m pytest
```

#### `tests/unit/`

Small tests that check one piece of code at a time.

- **`test_config.py`** — Checks YAML settings, command-line overrides, missing
  input files, and unsupported settings.
- **`test_baseline.py`** — Checks valid and invalid baseline files.
- **`test_pipeline.py`** — Checks successful validation, row-count mismatch,
  and cleanup using a fake Docker client.

Docker integration tests using a real PostgreSQL container have not been added
yet.

## Local generated folders

These folders may appear on a developer's computer. They are created by tools,
not maintained as project source:

- **`.venv/`** — The local Python environment and installed packages. Create it
  with `python3 -m venv .venv`.
- **`.pytest_cache/`** — Temporary information saved by pytest between test
  runs.
- **`resq.egg-info/`** — Package information generated when ResQ is installed
  in editable mode.

These generated folders are ignored by Git and do not need to be edited.
