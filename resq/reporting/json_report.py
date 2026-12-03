import json
import uuid
from dataclasses import asdict
from pathlib import Path

from resq.models import ValidationReport


def write_json_report(report: ValidationReport, output_dir: Path) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    timestamp = report.started_at.replace(":", "-").replace("+", "_")
    report_path = output_dir / f"resq-{timestamp}-{uuid.uuid4().hex[:8]}.json"
    data = asdict(report)
    data["schema_version"] = 1
    data["backup"] = str(report.backup)
    report_path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    return report_path
