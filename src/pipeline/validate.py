"""Validation: reject or flag records that cannot be trusted downstream.

A pipeline that silently loads bad rows is worse than one that fails loudly, so
validation returns both the clean rows and a structured list of problems.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date

from .config import SourceConfig


@dataclass
class ValidationReport:
    total: int = 0
    valid: int = 0
    rejected: int = 0
    issues: list[dict] = field(default_factory=list)

    def add_issue(self, row_number: int, field_name: str, message: str, value=None):
        self.issues.append({"row": row_number, "field": field_name, "message": message, "value": value})

    @property
    def ok(self) -> bool:
        return self.rejected == 0


def _is_number(s: str) -> bool:
    try:
        float(s)
        return True
    except (TypeError, ValueError):
        return False


def validate_rows(rows: list[dict], source: SourceConfig) -> tuple[list[dict], ValidationReport]:
    """Split rows into clean rows and a report of the problems found.

    Rules: the date must parse; every configured value column must be present and
    numeric; missing values in value columns are rejected (this pipeline does not
    impute, it quarantines).
    """
    report = ValidationReport(total=len(rows))
    clean: list[dict] = []

    for i, row in enumerate(rows, start=2):  # row 1 is the header
        problems = []

        raw_date = (row.get(source.date_column) or "").strip()
        if not raw_date:
            problems.append(("date", "missing date", raw_date))
        else:
            try:
                date.fromisoformat(raw_date)
            except ValueError:
                problems.append(("date", "unparseable date", raw_date))

        for col in source.value_columns:
            if col not in row:
                problems.append((col, "missing column", None))
                continue
            val = (row.get(col) or "").strip()
            if val == "":
                problems.append((col, "empty value", val))
            elif not _is_number(val):
                problems.append((col, "non-numeric value", val))

        if problems:
            report.rejected += 1
            for field_name, message, value in problems:
                report.add_issue(i, field_name, message, value)
        else:
            clean.append(row)

    report.valid = len(clean)
    return clean, report
