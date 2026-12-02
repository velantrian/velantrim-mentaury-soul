#!/usr/bin/env python3
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass
class LaneMetrics:
    marker_detected: int = 0
    json_extracted: int = 0
    schema_valid: int = 0
    parsed: int = 0
    admission_attempted: int = 0
    admission_accepted: int = 0
    operations_generated: int = 0
    operations_executed: int = 0
    operations_succeeded: int = 0
    persisted: int = 0
    restored: int = 0
    revision_applied: int = 0
    revision_verified: int = 0

    def as_dict(self) -> dict[str, int]:
        return asdict(self)


@dataclass
class CellMetrics:
    model: str
    config: str
    proposal: LaneMetrics = field(default_factory=LaneMetrics)
    revision: LaneMetrics = field(default_factory=LaneMetrics)

    def as_dict(self) -> dict[str, Any]:
        return {
            "model": self.model,
            "config": self.config,
            "proposal": self.proposal.as_dict(),
            "revision": self.revision.as_dict(),
        }
