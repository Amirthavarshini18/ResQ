# ResQ Project Internals

This guide explains what the folders and files in ResQ are for, in simple terms.
It describes the project as it exists now. Some folders are ready for future
work but do not contain the backup-testing features yet.

## How the command works today

When you run `resq validate`, ResQ:

1. Reads command-line options and an optional YAML settings file.
2. Checks that the backup, baseline, and output paths look valid.
3. Prints that backup validation has not been implemented yet.

It does **not** start Docker, restore a backup, check database contents, or make
reports yet.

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
└── tests/
    └── unit/
        └── test_config.py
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
  reads options, asks the config code to check them, and reports that the
  backup-testing engine is not implemented yet.
- **`config.py`** — Reads command options and optional YAML settings. It checks
  that required input files exist, accepts only supported settings, and checks
  the output path. Command-line values take priority over values in the YAML
  file.
- **`models.py`** — Holds shared data types for future validation results, plus
  error types used when configuration is invalid.

#### `resq/databases/`

Reserved for database-specific code. The planned PostgreSQL restore and query
support has not been added yet.

- **`__init__.py`** — Marks the folder as a Python package.

#### `resq/engine/`

Reserved for the main validation process and Docker resource management. The
restore pipeline and Docker lifecycle have not been added yet.

- **`__init__.py`** — Marks the folder as a Python package.

#### `resq/reporting/`

Reserved for creating JSON and Markdown validation reports. Report generation
has not been added yet.

- **`__init__.py`** — Marks the folder as a Python package.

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
  input files, unsupported settings, and the current `validate` command
  response.

The planned `tests/integration/` folder will hold tests that exercise ResQ
together with Docker and a real PostgreSQL container. It has not been created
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
