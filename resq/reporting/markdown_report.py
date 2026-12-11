import uuid
from pathlib import Path

from resq.models import ValidationReport
from resq.reporting.file_writer import write_atomic_text


def _cell(value: object) -> str:
    return str(value).replace("|", "\\|").replace("\n", " ")


def write_markdown_report(report: ValidationReport, output_dir: Path) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    timestamp = report.started_at.replace(":", "-").replace("+", "_")
    report_path = output_dir / f"resq-{timestamp}-{uuid.uuid4().hex[:8]}.md"
    lines = [
        "# ResQ Backup Check",
        "",
        f"- **Result:** {'PASS' if report.passed else 'FAIL'}",
        f"- **Backup:** `{report.backup}`",
        f"- **Started:** {report.started_at}",
        f"- **Restore time:** "
        + (
            f"{report.restore_duration_seconds:.2f} seconds"
            if report.restore_duration_seconds is not None
            else "Not completed"
        ),
        f"- **Cleanup complete:** {'Yes' if report.cleanup_complete else 'No'}",
        (
            f"- **Smoke-test time:** {report.smoke_duration_seconds:.2f} seconds"
            if report.smoke_duration_seconds is not None
            else "- **Smoke-test time:** Not configured"
        ),
        "",
        "| Check | Result | Details | Expected | Actual |",
        "|---|---|---|---:|---:|",
    ]
    for check in report.checks:
        lines.append(
            f"| {_cell(check.name)} | {'PASS' if check.passed else 'FAIL'} | "
            f"{_cell(check.message)} | {_cell(check.expected if check.expected is not None else '')} | "
            f"{_cell(check.actual if check.actual is not None else '')} |"
        )
    lines.append("")
    write_atomic_text(report_path, "\n".join(lines))
    return report_path
