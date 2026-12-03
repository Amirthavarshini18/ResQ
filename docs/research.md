# ResQ Decisions in Simple Terms

This document records decisions for the project described in [../README.md](../README.md).

## Use Python

**Choice:** Build ResQ for Python 3.12 and newer. Use Python 3.13.5 for the initial development and tests.

**Why:** Python has useful tools for Docker, databases, and report files. Supporting Python 3.12 and newer lets the project run with the available Python 3.13.5 installation while keeping compatibility with 3.12.

**Other choices considered:** Go, Java, and .NET. They are more powerful in some situations, but they would add unnecessary setup work at this stage.

## Use Docker securely

**Choice:** Use the Python Docker SDK.

**Why:** Every database restore and smoke test can run in a fresh container. ResQ can also remove Docker resources after success or failure.

**Other choices considered:** Running Docker commands directly from the shell or using Docker Compose. The SDK gives better control, and Compose is not needed yet.

## Start with PostgreSQL

**Choice:** Support PostgreSQL first.

**Why:** PostgreSQL provides standard tools for `.dump` and `.sql` backups.

**Other choices considered:** Supporting many databases immediately. This is too large for the first version.

Later, the database design should allow MySQL and SQL Server support to be added.

## Use a JSON baseline

**Choice:** Store expected row counts and required tables in a JSON file.

**Why:** A baseline gives ResQ clear values to check without accessing the production database.

**Other choices considered:** Reading values directly from production. This is unsafe and could expose or change production data.

The baseline can include:

- table names
- expected row counts
- required tables

## Run application smoke tests

**Choice:** Run simple configured commands against the restored database.

**Why:** The README does not require a specific application framework, so a framework-neutral approach is easiest.

**Other choices considered:** Supporting each framework separately. This can come later.

## Create two report formats

**Choice:** Create both JSON and Markdown reports.

**Why:** JSON works well with scripts and CI systems. Markdown is easy for people to read.

**Other choices considered:** Terminal-only output or JSON-only output. Both would cover fewer use cases.

## Provide one main CLI command

**Choice:** Use this command format:

```bash
resq validate --backup <path> --baseline <json> [--config <yaml>] [--output <dir>] [--database postgres]
```

**Why:** It is simple, scriptable, and directly follows the validation steps.
