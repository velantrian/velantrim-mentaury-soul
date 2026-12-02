"""Observation Lab bridge + ONE additional declared op: ``revise``.

``revise`` is a thin pass-through to the EXISTING P0-014 command REVISE_BELIEF (core `BeliefLifecycle`):
new statement + reason + evidence_refs, kept in the belief ``history`` (lineage). The core is not modified; the
Observation Lab bridge is subclassed, not edited. Terminal statuses and the evidence-gate-owned statuses are
refused by the core itself (not bypassed here).
"""
from __future__ import annotations

from typing import Any

import ea3_env  # noqa: F401  (sets sys.path)
from obslab.bridge import _ID_RE, _TS_RE, BridgeError, MentauryBridge


class RemedBridge(MentauryBridge):
    def apply(self, op: dict[str, Any], *, at: str) -> dict[str, Any]:
        if op.get("op") != "revise":
            return super().apply(op, at=at)
        if self.store is None:
            raise BridgeError("bridge is not open")
        if not _TS_RE.match(at):
            raise BridgeError(f"timestamp must be canonical UTC 'YYYY-MM-DDTHH:MM:SSZ': {at!r}")
        belief_id = op.get("belief_id")
        if not isinstance(belief_id, str) or not _ID_RE.match(belief_id):
            raise BridgeError(f"belief_id must match {_ID_RE.pattern}: {belief_id!r}")
        history = self._history(belief_id)
        version = history[-1]["event"].stream_version if history else 0
        state = self._fold(history)
        result = self._op_revise(op, belief_id, state, version, at)
        result.update({"op": "revise", "belief_id": belief_id, "at": at, "stream_version_before": version})
        return result

    def _op_revise(self, op: dict[str, Any], belief_id: str, state: Any, version: int, at: str) -> dict[str, Any]:
        a = self.api
        if version == 0:
            return {"accepted": False, "rejection_code": "BRIDGE_UNKNOWN_BELIEF",
                    "message": "no such belief; declare a claim first", "event_ids": []}
        statement = str(op["new_statement"])
        if len(statement) > 240:
            raise BridgeError("statement longer than 240 chars (PayloadAdmissionBudget)")
        from mentaury.beliefs import REVISE_BELIEF  # core constant, importable once the bridge loaded src
        admission = a.OperationAdmissionState(self.op_budget)
        command = self._command(
            admission, belief_id, f"revise-{version + 1}", REVISE_BELIEF, "revise-belief/v1",
            {"belief_id": belief_id, "expected_revision": state["revision"], "new_statement": statement,
             "new_status": str(op.get("new_status") or state["status"]), "reason": str(op["reason"]),
             "evidence_refs": [str(r) for r in op["evidence_refs"]],
             "addressed_contradiction_ids": [str(r) for r in op.get("addressed_contradiction_ids", [])]},
            version, at)
        decision = a.BeliefLifecycle().decide(command, state)
        ids = self._persist(belief_id, version, f"revise-{version + 1}", at, tuple(decision.domain_events),
                            admission) if decision.accepted else None
        return self._result(decision, ids)
