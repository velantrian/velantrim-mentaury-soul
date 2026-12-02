#!/usr/bin/env python3
"""F05 — metric integrity: separate structural vs durable counters."""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass
class ExperienceLaneMetrics:
    """One lane: proposal or revision."""

    marker_detected: int = 0
    json_extracted: int = 0
    schema_valid: int = 0
    admission_attempted: int = 0
    admission_accepted: int = 0
    persisted: int = 0
    restored: int = 0
    revision_applied: int = 0  # only meaningful on revision lane / after revision ops

    def as_dict(self) -> dict[str, int]:
        return asdict(self)


@dataclass
class RunMetrics:
    proposal: ExperienceLaneMetrics = field(default_factory=ExperienceLaneMetrics)
    revision: ExperienceLaneMetrics = field(default_factory=ExperienceLaneMetrics)
    notes: list[str] = field(default_factory=list)

    def as_dict(self) -> dict[str, Any]:
        return {
            "proposal": self.proposal.as_dict(),
            "revision": self.revision.as_dict(),
            "notes": list(self.notes),
            "integrity_rule": (
                "diagnostic_acceptance_does_not_equal_durable_persistence; "
                "count admission_accepted separately from persisted/restored"
            ),
        }


def empty_run_metrics() -> dict[str, Any]:
    return RunMetrics(
        notes=[
            "marker_detected != schema_valid",
            "admission_accepted != persisted",
            "fixture success != real-model success",
        ]
    ).as_dict()
