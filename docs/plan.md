# Implementation Plan: ResQ

**Date**: 2026-12-03 | **Spec**: ../README.md-derived requirements

## Summary

Build a backup test tool that works safely in Docker. It will take a PostgreSQL backup, restore it in a temporary database, compare it with an expected-data list, optionally test the application, and create easy-to-read reports.

## Technical Context

**Language/Version**: Python 3.12 or newer (implemented and tested with Python 3.13.5)
**Primary Dependencies**: Docker SDK for Python, PyYAML, pytest
**Storage**: No permanent application database; baseline and report files are stored on the local computer
**Testing**: Small unit tests with pytest; Docker tests; cleanup checks
**Target Platform**: Linux, macOS, or Windows hosts with Docker Engine
**Performance Goals**: Restore duration is measured accurately and reported per run; support clean cancellation and bounded container startup
**Constraints**:
- Never contact or change the production database.
- Remove every temporary database, container, and network after testing.
- Check all file paths before starting Docker.
- Clearly show whether each check passed or failed.

## Constitution Check

*GATE: No constitution.md exists; these checks are derived from the README and implementation constraints.*

| Principle | Check | Status |
|---|---|---|
| No production risk | Database tests run only in an isolated container | PASS |
| Correct restoration | Restore success, duration, and errors are recorded | PASS |
| Correct data | Restored data is compared with an expected-data list | PASS |
| Application usability | Optional smoke tests run only against the restored database | PASS |
| Clear audit trail | Reports include every check and the final result | PASS |
| Easy to extend | Database and smoke-test support use simple interfaces | PASS |

## Applied Guidelines
No existing migration rule matches this project. No framework-specific rule applies.

## Implementation Steps

### Step 1: [Cross-cutting] Establish project structure and CLI
- **Requirements**: REQ-001, REQ-008
- **Design inputs**: ../README.md, research.md
- **Description**: Set up the Python folders and command-line entry point. Add settings loading, file checks, logging, tests, and simple result types.
- **Plan items**:
  - **1.1** Create the package layout, pyproject configuration, CLI entry point, and result/exception types.
  - **1.2** Implement backup, baseline, and output argument validation and configuration merging.

### Step 2: [Cross-cutting] Implement database adapter contracts
- **Requirements**: REQ-002, REQ-003, REQ-009
- **Design inputs**: ../README.md, research.md
- **Description**: Create a shared database interface and a PostgreSQL implementation for starting a database, restoring files, checking tables, and counting rows.
- **Plan items**:
  - **2.1** Define the database-adapter contract and supported-backup metadata.
  - **2.2** Implement PostgreSQL restore and health-check behavior for `.dump` and `.sql` files.
  - **2.3** Add baseline parsing and adapter-independent integrity validation, including configured record relationships and expected field values.

### Step 3: [Cross-cutting] Build isolated Docker lifecycle
- **Requirements**: REQ-002, REQ-004
- **Design inputs**: ../README.md, research.md
- **Description**: Start temporary containers and networks. Give the backup as read-only input. Do not publish ports. Remove every created resource and record restore time.
- **Plan items**:
  - **3.1** Implement Docker availability and image-preparation checks.
  - **3.2** Implement container, network, and volume lifecycle with guaranteed cleanup.
  - **3.3** Execute restore operations while capturing status, duration, and logs.

### Step 4: [Cross-cutting] Implement validation pipeline
- **Requirements**: REQ-003, REQ-005
- **Design inputs**: ../README.md, research.md
- **Description**: Run restore, data checks, smoke tests, and report creation in the correct order through one main pipeline.
- **Plan items**:
  - **4.1** Implement restore completion and data-validation pipeline stages.
  - **4.2** Implement configurable application smoke-test execution against the restored database.
  - **4.3** Implement overall pass/fail evaluation and actionable failure reasons.

### Step 5: [Cross-cutting] Generate reports and exit codes
- **Requirements**: REQ-006, REQ-008
- **Design inputs**: ../README.md, research.md
- **Description**: Create JSON and Markdown reports with backup details, duration, each check, differences, and cleanup status.
- **Plan items**:
  - **5.1** Add JSON report serialization and stable schema fields.
  - **5.2** Add Markdown report rendering with pass/fail tables and discrepancy details.
  - **5.3** Map result states to CLI exit codes and concise terminal summaries.

### Step 6: [Cross-cutting] Add integration coverage and documentation
- **Requirements**: REQ-007, REQ-009
- **Design inputs**: ../README.md
- **Description**: Test successful restore, damaged backup, data mismatch, smoke-test success/failure, and cleanup. Write setup and usage instructions.
- **Plan items**:
  - **6.1** Add unit tests for CLI, baseline validation, result evaluation, and rendering.
  - **6.2** Add Docker integration tests and cleanup assertions.
  - **6.3** Document prerequisites, baseline format, smoke-test configuration, reports, and supported databases.

## Project Structure

```text
.
├── README.md
├── docs/
│   ├── internals.md
│   ├── plan.md
│   └── research.md
├── pyproject.toml
├── resq/
│   ├── __init__.py
│   ├── cli.py
│   ├── config.py
│   ├── models.py
│   ├── reporting/
│   │   ├── baseline.py
│   │   ├── json_report.py
│   │   └── markdown_report.py
│   ├── databases/
│   │   ├── base.py
│   │   └── postgres.py
│   ├── engine/
│   │   ├── pipeline.py
│   │   └── lifecycle.py
│   ├── smoke/
│   │   └── runner.py
└── tests/
    └── unit/
```

## Testing Strategy

- **Application type**: Command-line tool
- **Important checks**:
  1. Valid backup restores and passes row-count, configured relationship, and expected-value checks.
  2. Corrupt or unreadable backup fails with a restoration report.
  3. Restored row-count mismatch produces actionable discrepancies.
  4. Configured application smoke test succeeds or fails against the restored database.
  5. Containers and networks are removed after success and failure.
- **Main test tools**: pytest and Docker
- **Fallback testing**:
  - Docker tests → mocked Docker lifecycle tests. Real Docker is needed for the full test.
  - Browser tests are not needed because there is no browser interface.
- **Required environment**: Docker, Python 3.12+, a PostgreSQL Docker image, and Docker Python dependencies
- **Known gap**: Mocked Docker tests cannot prove that a real backup restore works.
- **Test data**: Use small temporary PostgreSQL backup or SQL files. Use unique names and remove all test data.
- **Pass criteria**: Restore successfully, find no unresolved data differences, pass configured smoke tests, and leave no temporary containers or networks.
- **Review checks**: Logs show isolation, cleanup happens after success and failure, reports show metrics and differences, and ../README.md instructions are correct.

## Requirement Mapping

| REQ ID | Description | Plan Items | Implementation Evidence |
|--------|-------------|------------|------------------------|
| REQ-001 | Users can ingest a database backup file through the CLI | 1.1, 1.2 | resq/cli.py, resq/config.py |
| REQ-002 | ResQ restores backups only in disposable Docker containers | 2.2, 3.1, 3.2, 3.3 | resq/databases/postgres.py, resq/engine/lifecycle.py |
| REQ-003 | ResQ compares restored row counts, required tables, configured relationships, and selected record values with a baseline | 2.3, 4.1 | resq/reporting/baseline.py, resq/databases/base.py, resq/databases/postgres.py, resq/engine/pipeline.py |
| REQ-004 | ResQ measures and reports restoration duration | 3.3, 5.1 | resq/engine/lifecycle.py, resq/reporting/json_report.py |
| REQ-005 | ResQ runs configurable application smoke tests against restored data | 4.2 | resq/smoke/runner.py |
| REQ-006 | ResQ emits actionable pass/fail reports | 5.1, 5.2, 5.3 | resq/reporting/json_report.py, resq/reporting/markdown_report.py |
| REQ-007 | ResQ provides Docker integration and unit verification | 6.1, 6.2 | tests/unit/, tests/integration/ |
| REQ-008 | ResQ provides a scriptable CLI and machine-readable output | 1.1, 1.2, 5.1, 5.3 | resq/cli.py, resq/reporting/json_report.py |
| REQ-009 | ResQ supports extensible database adapters | 2.1, 2.2, 6.3 | resq/databases/base.py, resq/databases/postgres.py |

## Task Breakdown

### Phase 1: Setup

- [x] T001 [P] [Plan:1.1] Create pyproject.toml with Python 3.12+, CLI entry point, runtime dependencies, and pytest configuration
- [x] T002 [P] [Plan:1.1] Create resq package modules and domain models in resq/__init__.py and resq/models.py
- [x] T003 [Plan:1.1,1.2] Implement argument parsing and configuration loading in resq/cli.py and resq/config.py
- [x] T004 [P] [Plan:1.2] Check backup, baseline, output, and database settings in resq/config.py

### Phase 2: Foundational

- [x] T005 [Plan:2.1] Define the database adapter contract in resq/databases/base.py
- [x] T006 [Plan:2.3] Read and validate JSON table-count baselines in resq/reporting/baseline.py
- [x] T007 [Plan:2.2] Implement PostgreSQL restore and row-count queries in resq/databases/postgres.py
- [x] T008 [Plan:2.3] Compare expected and restored table counts in resq/engine/pipeline.py
- [x] T009 [Plan:3.1] Check Docker and find or download the PostgreSQL image in resq/engine/lifecycle.py
- [x] T010 [Plan:3.2] Start an isolated temporary database and mount the backup read-only in resq/engine/lifecycle.py
- [x] T011 [Plan:3.2] Remove the temporary container and its storage in resq/engine/pipeline.py

### Phase 3: Isolated Restoration

- [x] T012 [US1] [Plan:3.3] Restore SQL and custom-format PostgreSQL backups and capture output in resq/databases/postgres.py
- [x] T013 [US1] [Plan:3.3] Measure restore duration in resq/engine/pipeline.py
- [x] T014 [US1] [Plan:4.1] Run container startup, restore, and data checks in order in resq/engine/pipeline.py
- [x] T015 [US1] [Plan:4.3] Add restore failures to the report with useful error details in resq/engine/pipeline.py

### Phase 4: Integrity Validation

- [x] T016 [US2] [Plan:2.3,4.1] Query expected tables and actual row counts in resq/databases/postgres.py
- [x] T017 [US2] [Plan:2.3,4.3] Show row-count differences in resq/engine/pipeline.py
- [x] T018 [US2] [Plan:4.3] Set the overall pass/fail result from restore, data checks, and cleanup in resq/engine/pipeline.py
- [x] T033 [Plan:2.3,4.1] Check configured record relationships and report missing references in resq/reporting/baseline.py, resq/databases/postgres.py, and resq/engine/pipeline.py
- [x] T034 [Plan:2.3,4.1] Compare selected restored record fields with baseline values in resq/reporting/baseline.py, resq/databases/postgres.py, and resq/engine/pipeline.py; document the baseline format in README.md, docs/internals.md, and examples/demo_baseline.json

### Phase 5: Application Smoke Tests

- [x] T019 [US3] [Plan:4.2] Implement configurable smoke-test Docker command execution in resq/smoke/runner.py
- [x] T020 [US3] [Plan:4.2] Inject temporary database variables into smoke containers and keep production endpoints separate
- [x] T021 [US3] [Plan:4.3] Capture smoke-test status, output, duration, and failure details in resq/models.py

### Phase 6: Reporting

- [x] T022 [P] [US4] [Plan:5.1] Save validation results as JSON in resq/reporting/json_report.py
- [x] T023 [P] [US4] [Plan:5.2] Save validation results as Markdown in resq/reporting/markdown_report.py
- [x] T024 [US4] [Plan:5.3] Print the result and return the matching command exit code in resq/cli.py
- [x] T025 [US4] [Plan:5.1,5.2] Validate report output and write each report atomically in resq/reporting/

### Phase 7: Verification and Documentation

- [x] T026 [P] [Plan:6.1] Add unit tests for CLI settings and configuration validation in tests/unit/test_config.py
- [x] T027 [P] [Plan:6.1] Add unit tests for baseline parsing and smoke configuration in tests/unit/test_baseline.py and tests/unit/test_smoke.py
- [x] T028 [P] [Plan:6.1] Add unit tests for report rendering and exit-code mapping in tests/unit/test_reporting.py
- [x] T029 [Plan:6.2] Add real PostgreSQL Docker integration fixtures in tests/integration/conftest.py
- [x] T030 [Plan:6.2] Test SQL and .dump restore, invalid SQL, missing table, row-count mismatch, and cleanup in tests/integration/test_docker_restore.py
- [x] T031 [P] [Plan:6.3] Document installation, Docker prerequisites, CLI usage, and baseline format in README.md
- [x] T032 [P] [Plan:6.3] Document smoke-test configuration, report schema, supported formats, and adapter extensibility in README.md
