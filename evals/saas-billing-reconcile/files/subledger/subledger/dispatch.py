"""Report formatting dispatcher."""

import csv
import io
import json
from typing import Any

from .errors import ValidationError

ALLOWED_FORMATS = ("json", "csv", "text")


class ReportFormatter:
    def render(self, report: dict[str, Any], fmt: str) -> str:
        if fmt not in ALLOWED_FORMATS:
            raise ValidationError(f"Unsupported format: {fmt}")
        handler = getattr(self, f"_format_{fmt}")
        return handler(report)

    def _format_json(self, report: dict[str, Any]) -> str:
        return json.dumps(report, indent=2, ensure_ascii=False)

    def _format_csv(self, report: dict[str, Any]) -> str:
        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow(
            [
                "tenant_id",
                "tenant_name",
                "currency",
                "invoiced_cents",
                "settled_cents",
                "delta_cents",
            ]
        )
        for row in report["tenants"]:
            writer.writerow(
                [
                    row["tenant_id"],
                    row["tenant_name"],
                    row["currency"],
                    row["invoiced_cents"],
                    row["settled_cents"],
                    row["delta_cents"],
                ]
            )
        return buf.getvalue().rstrip("\r\n")

    def _format_text(self, report: dict[str, Any]) -> str:
        lines = [
            f"Reconciliation for {report['billing_month']} "
            f"({report['tenant_count']} tenants, status: {report['status']})"
        ]
        for row in report["tenants"]:
            lines.append(
                f"- {row['tenant_id']} ({row['tenant_name']}): "
                f"invoiced={row['invoiced_display']}, "
                f"settled={row['settled_display']}, "
                f"delta={row['delta_cents']}c"
            )
        return "\n".join(lines)
