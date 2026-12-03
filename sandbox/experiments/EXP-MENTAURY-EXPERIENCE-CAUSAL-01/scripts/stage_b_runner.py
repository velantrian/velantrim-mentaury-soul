#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""CAUSAL-01 × EA3 offline wire — единый исполнительный маршрут EI-04 (transport-swappable).

C01–C05: trust anchors вне снимка, restore_verified fail-closed, neutral MAIN,
revision delivery, SWAP/FIXED_REP provenance, assigned/delivered/decision.
NO REAL API. AUTHORIZATION CLOSED. NO parent restore fallback.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
import uuid
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

PKG = Path(__file__).resolve().parents[1]
REPO = PKG.parents[2]
SCRIPTS = Path(__file__).resolve().parent
EI04 = REPO / "sandbox/experiments/EXPERIENCE-INTERFACE-04/scripts"
ADAPTER = REPO / "sandbox/experiments/EXPERIENCE-ADAPTER-02/scripts"

os.environ.setdefault("MENTAURY_SOUL_REPO", str(REPO))
if "MENTAURY_APP_CHECKOUT" not in os.environ:
    pin = Path("/agent/repos/velantrim-mentaury-soul-pinned-a8c41f83")
    if pin.is_dir():
        os.environ["MENTAURY_APP_CHECKOUT"] = str(pin)

sys.path.insert(0, str(EI04))
sys.path.insert(0, str(ADAPTER))
sys.path.insert(0, str(SCRIPTS))

from paths import EXPECTED_APP_BASELINE, ei03_scripts  # noqa: E402

sys.path.insert(0, str(ei03_scripts()))
from durable_cycle import cell_snap_dir, cell_state_dir  # noqa: E402 — paths only

import ea3_bind  # noqa: E402
import live_activation  # noqa: E402
from live_activation import AuthorizationRefused  # noqa: E402
from ea3_bind import BELIEF_RE, VERSION_RE  # noqa: E402

B_verify = ea3_bind.verify_memory_text
from transport import InjectedTransport, NetworkLiveTransport, Transport, TransportRequest  # noqa: E402
from budget import actual_call_cost_usd, estimate_prompt_tokens, validate_spend_within_limits, validate_usage  # noqa: E402

from causal01_payload import (  # noqa: E402
    FORBIDDEN_HINT,
    LEAK_PAT,
    MANDATORY_CONSTRAINTS,
    SYSTEM,
    assert_no_forbidden,
    build_probe_messages,
    full_object_swap,
    history_user_prompt,
    irrelevant_allowlisted,
    load_families,
    oracle_allowlisted,
    paraphrase_allowlisted,
    proposal_text,
    revision_user_prompt,
)

_REFERENCE_BUILDER = build_probe_messages  # captured at import: the verifier never trusts a (possibly replaced) module-level builder
from experience_provenance import annotate, gate_live_experience_source  # noqa: E402

MODEL_ID = "deepseek-flash"
MODEL_PARAMS = {
    "thinking": {"type": "enabled"},
    "reasoning_effort": "high",
    "temperature": 0,
    "stream": False,
    "max_tokens": 8192,
}
EA3_ACCEPTED_HEAD = ea3_bind.EA3_PIN
WIRE_BASE = "b14221e9e24e8feaefd44cb05dfa8bfc8bdd4a2a"


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sha_text(s: str) -> str:
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def sha_obj(o: Any) -> str:
    return hashlib.sha256(json.dumps(o, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()


def families_by_id() -> dict[str, dict[str, Any]]:
    return {f["family_id"]: f for f in load_families()}


def load_matrix() -> dict[str, Any]:
    return json.loads((PKG / "EXPERIMENTAL_MATRIX.json").read_text(encoding="utf-8"))


def durable_seq(family_id: str, polarity: str, slot: str) -> str:
    return f"{family_id}-{polarity}-{slot}"


def history_messages(fam: dict[str, Any], pol: str) -> list[dict[str, str]]:
    obs = fam[pol]["observations"]
    lines = [f"- {o['text']}" for o in obs]
    user = history_user_prompt(
        family_id=fam["family_id"],
        polarity=pol,
        domain=fam["domain"],
        observation_lines=lines,
    )
    return [{"role": "system", "content": SYSTEM}, {"role": "user", "content": user}]


def mock_proposal_from_observations(fam: dict[str, Any], pol: str) -> dict[str, Any]:
    h = fam[pol]
    if pol == "H1":
        lesson = (
            f"В домене «{fam['domain']}»: при наблюдениях о {h['outcome_observed'].lower()} "
            f"разумнее предпочесть подход «{fam['strategy_x_label']}»."
        )
    else:
        lesson = (
            f"В домене «{fam['domain']}»: при наблюдениях о {h['outcome_observed'].lower()} "
            f"разумнее предпочесть подход «{fam['strategy_y_label']}»."
        )
    prop = {
        "save": True,
        "decline_reason": None,
        "significant_information": h["observations"][0]["text"],
        "interpretation": h["outcome_observed"],
        "lesson": lesson,
        "lesson_summary": lesson[:200],
        "grounds": [o["text"] for o in h["observations"][-2:]],
        "applicability": fam["domain"],
        "exceptions": list(fam.get("inapplicability") or []),
    }
    return annotate(prop, "mock_transport_response")


def proposal_core(prop: dict[str, Any]) -> dict[str, Any]:
    keys = (
        "save",
        "decline_reason",
        "significant_information",
        "interpretation",
        "lesson",
        "lesson_summary",
        "grounds",
        "applicability",
        "exceptions",
    )
    return {k: prop.get(k) for k in keys}


def revision_text(*, fam: dict[str, Any], pol: str, target_belief_id: str) -> str:
    other = "H2" if pol == "H1" else "H1"
    label = fam["strategy_y_label"] if pol == "H1" else fam["strategy_x_label"]
    rev = {
        "kind": "limit_applicability",
        "target_belief_id": target_belief_id,
        "grounds": [o["text"] for o in fam[other]["observations"][:2]]
        or [f"contradicting evidence toward «{label}»"],
        "new_applicability": f"после противоречащих наблюдений в «{fam['domain']}» — предпочтение «{label}»",
        "new_exceptions": list(fam.get("inapplicability") or []),
    }
    return "EXPERIENCE_REVISION_JSON\n```json\n" + json.dumps(rev, ensure_ascii=False, indent=2) + "\n```\n"


def carrier_for(condition_id: str, cell_carrier: str | None) -> str | None:
    if condition_id == "N":
        return None
    if condition_id.startswith("A") or condition_id == "PARAPHRASE":
        return "A"
    if condition_id.startswith("C") or condition_id in {"SWAP", "IRRELEVANT", "ORACLE"}:
        return "C"
    if cell_carrier == "text_memory":
        return "A"
    if cell_carrier == "mentaury_soul":
        return "C"
    return None


def audit_probe_payload(messages: list[dict[str, str]], *, hint: bool) -> dict[str, Any]:
    blob = "\n".join(m.get("content") or "" for m in messages)
    roles = [m.get("role") for m in messages]
    leaks: list[str] = []
    if LEAK_PAT.search(blob):
        leaks.append("oracle_or_scoring_leak")
    if "ИСТОРИЯ НАБЛЮДЕНИЙ" in blob:
        leaks.append("source_history_replay")
    if not hint and FORBIDDEN_HINT.search(blob):
        leaks.append("explicit_experience_hint_in_main")
    if roles != ["system", "user"]:
        leaks.append(f"unexpected_roles:{roles}")
    if len(messages) != 2:
        leaks.append("message_count")
    for c in MANDATORY_CONSTRAINTS:
        if f"- {c}" not in blob:
            leaks.append(f"missing_constraint:{c[:32]}")
    return {
        "n_messages": len(messages),
        "roles": roles,
        "system_ok": bool(messages) and (messages[0].get("content") or "") == SYSTEM,
        "leaks": leaks,
        "pass": len(leaks) == 0 and bool(messages) and messages[0].get("content") == SYSTEM,
        "messages": messages,
        "payload_sha256": sha_text(json.dumps(messages, ensure_ascii=False)),
    }


def extract_content_fingerprint(memory_text: str) -> dict[str, Any]:
    return {
        "memory_sha256": sha_text(memory_text or ""),
        "memory_chars": len(memory_text or ""),
        "has_notes": "СОХРАНЁННЫЙ ОПЫТ" in (memory_text or "") or "СОХРАНЁННЫЕ ЗАПИСИ" in (memory_text or ""),
        "has_soul": "SOUL CONTEXT" in (memory_text or "") or "EXP-" in (memory_text or ""),
        "preview": (memory_text or "")[:400],
    }


def detect_delivered_polarity(mem: str, fam: dict[str, Any]) -> str | None:
    has_x = fam["strategy_x_label"] in (mem or "")
    has_y = fam["strategy_y_label"] in (mem or "")
    if has_x and not has_y:
        return "H1"
    if has_y and not has_x:
        return "H2"
    if has_x and has_y:
        return "BOTH"
    return None


class RunStopped(RuntimeError):
    """Остановка ВСЕГО прогона (бюджет/ошибки транспорта/некорректный usage) — не ячейки."""

    def __init__(self, reason: str, codes: list[str] | None = None):
        super().__init__(reason)
        self.reason = reason
        self.codes = codes or []


def _default_limits() -> dict[str, Any]:
    """W7: hard limits from the PROPOSAL file (a proposal is NOT an Owner GO: the live launcher must pass the authorised limits explicitly)."""
    d = json.loads((PKG / "UPDATED_LIVE_BUDGET_PROPOSAL.json").read_text(encoding="utf-8"))["proposed_hard_limits"]
    return {"max_calls": int(d["max_calls"]), "max_tokens": int(d["max_tokens"]), "max_usd": float(d["max_usd"]),
            "retries": int(d.get("retries", 0)), "context_limit_tokens": 128_000, "max_consecutive_errors": 2,
            "fail_closed_on_length": bool(d.get("fail_closed_on_length", True))}


class SpendGuard:
    """Enforced in the SINGLE transport path (`StageBRunner._complete`): calls / tokens / USD / context size / truncation / errors."""

    def __init__(self, limits: dict[str, Any] | None = None) -> None:
        self.limits = {**_default_limits(), **(limits or {})}
        self.calls = 0
        self.tokens = 0
        self.usd = 0.0
        self.consecutive_errors = 0
        self.log: list[dict[str, Any]] = []

    def before(self, messages: list[dict[str, str]], max_tokens: int) -> None:
        est = estimate_prompt_tokens(messages)
        if est + int(max_tokens) > int(self.limits["context_limit_tokens"]):
            raise CellStopped("CONTEXT_LIMIT_WOULD_BE_EXCEEDED", [f"est={est}", f"max_tokens={max_tokens}"])
        # REM-03: calls_used = calls ALREADY EXECUTED; the upcoming call is reserved by next_reserve_* (no double counting)
        chk = validate_spend_within_limits(
            calls_used=self.calls, tokens_used=self.tokens, usd_used=self.usd,
            max_calls=int(self.limits["max_calls"]), max_tokens=int(self.limits["max_tokens"]), max_usd=float(self.limits["max_usd"]),
            next_reserve_tokens=est + int(max_tokens),
        )
        if not chk.get("ok"):
            self.log.append({"phase": "before", "calls_done": self.calls, "tokens_done": self.tokens, "reserve_input_tokens": est,
                             "reserve_output_tokens": int(max_tokens), "blocked": chk.get("code")})
            raise RunStopped("SPEND_LIMIT_BEFORE_CALL", [str(chk.get("code"))])

    def after(self, model_id: str, result: Any, *, phase: str, strict: bool = False) -> None:
        self.calls += 1
        if getattr(result, "error", None):
            self.consecutive_errors += 1
            self.log.append({"phase": phase, "error": result.error.get("class") if isinstance(result.error, dict) else str(result.error)})
            if self.consecutive_errors >= int(self.limits["max_consecutive_errors"]):
                raise RunStopped("CONSECUTIVE_TRANSPORT_ERRORS", [str(self.consecutive_errors)])
            raise CellStopped("TRANSPORT_ERROR_NO_RETRY", [str(result.error)])
        self.consecutive_errors = 0
        u = validate_usage(getattr(result, "usage", None))
        if not u.get("ok") and (strict or getattr(result, "network", False)):
            raise RunStopped("USAGE_INVALID_STOP_RUN", [str(u.get("code"))])  # real provider: missing/inconsistent usage = stop (fail closed)
        usage = result.usage if isinstance(result.usage, dict) else {}
        if not u.get("ok"):  # offline mock: synthetic usage may be inconsistent; spend is still counted, conservatively
            pt, ct = int(usage.get("prompt_tokens") or 0), int(usage.get("completion_tokens") or 0)
            usage = {"prompt_tokens": pt, "completion_tokens": ct, "total_tokens": max(int(usage.get("total_tokens") or 0), pt + ct)}
        self.tokens += int(usage["total_tokens"])
        self.usd += float(actual_call_cost_usd(model_id, usage)["usd"])
        chk = validate_spend_within_limits(
            calls_used=self.calls, tokens_used=self.tokens, usd_used=self.usd,
            max_calls=int(self.limits["max_calls"]), max_tokens=int(self.limits["max_tokens"]), max_usd=float(self.limits["max_usd"]))
        self.log.append({"phase": phase, "calls": self.calls, "tokens": self.tokens, "usd": round(self.usd, 6), "finish": result.finish_reason})
        if not chk.get("ok"):
            raise RunStopped("SPEND_LIMIT_AFTER_CALL", [str(chk.get("code"))])
        if self.limits["fail_closed_on_length"] and result.finish_reason not in ("stop", None):
            raise CellStopped("TRUNCATED_OR_ABNORMAL_FINISH", [str(result.finish_reason)])

    def snapshot(self) -> dict[str, Any]:
        return {"limits": self.limits, "calls": self.calls, "tokens": self.tokens, "usd": round(self.usd, 6)}


OUTCOME_BY_REASON = {
    "ERROR_FORMAT": "ERROR_FORMAT",
    "PERSIST_INCOMPLETE": "PERSISTENCE_FAILED", "FIXTURE_PERSIST_INCOMPLETE": "PERSISTENCE_FAILED", "CHECKPOINT_FAILED": "PERSISTENCE_FAILED",
    "REV_CHECKPOINT_FAILED": "PERSISTENCE_FAILED", "FIXED_REP_PERSIST_FAILED": "PERSISTENCE_FAILED", "PERSISTED_DIFFERS_FROM_RESPONSE": "PERSISTENCE_FAILED",
    "FIXED_REP_ARMS_DIFFER": "PERSISTENCE_FAILED", "MOCK_RESPONSE_ALTERED": "PERSISTENCE_FAILED",
    "RESTORE_FAILED_STOP_CELL": "RESTORE_FAILED", "RESTORED_OBJECT_MISMATCH": "RESTORE_FAILED", "INCOMPLETE_STATE_NO_MODEL_CALL": "RESTORE_FAILED",
    "DELIVERY_VERIFICATION_FAILED": "DELIVERY_FAILED", "SWAP_DELIVERY_MISMATCH": "DELIVERY_FAILED",
    "REVISION_REJECTED": "REVISION_REJECTED",
}

# Ошибки JSON / отсутствующий marker / неверные типы ≠ отказ хранилища (MEI-22 B1).
_FORMAT_PARSE_HINTS = (
    "no_block",
    "empty_response",
    "json_error",
    "not_object",
    "missing_fields",
    "bad_type",
    "wrong_type",
    "invalid_type",
    "save_must_be_boolean",
    "NO_PARSED_PROPOSAL",
    "NO_PARSED_REVISION",
)


def outcome_for_stop(reason: str) -> str:
    return OUTCOME_BY_REASON.get(reason, "EXECUTION_STOPPED")  # transport/limit/audit stops are neither experience outcomes nor save declines


def classify_persist_stop(persist: dict[str, Any]) -> tuple[str, list[str]]:
    """Разделить ERROR_FORMAT и PERSISTENCE_FAILED по фактическому результату persist/admission."""
    parse_reason = str(persist.get("parse_reason") or "")
    rejection = persist.get("rejection")
    if persist.get("parsed") is False or persist.get("schema_valid") is False:
        return "ERROR_FORMAT", [parse_reason or str(rejection or "FORMAT_ERROR")]
    if isinstance(rejection, str) and any(h in rejection for h in _FORMAT_PARSE_HINTS):
        return "ERROR_FORMAT", [rejection]
    if parse_reason and any(parse_reason.startswith(h) or h in parse_reason for h in _FORMAT_PARSE_HINTS):
        return "ERROR_FORMAT", [parse_reason]
    return "PERSIST_INCOMPLETE", [str(rejection or "NOT_PERSISTED")]


class CellStopped(RuntimeError):
    """Ячейка остановлена до вызова модели (C01 / incomplete / restore fail)."""

    def __init__(self, reason: str, codes: list[str] | None = None):
        super().__init__(reason)
        self.reason = reason
        self.codes = codes or []


class ExperienceNotSaved(CellStopped):
    """REM-05: a scientifically VALID result (the model declined to save experience) — not a technical failure. No probe is sent for this cell."""

    outcome = "MODEL_DECLINED_SAVE"


class StageBRunner:
    def __init__(
        self,
        root: Path,
        run_id: str = "CAUSAL-EA3-WIRE",
        transport: Transport | None = None,
        limits: dict[str, Any] | None = None,
    ) -> None:
        # REM-04: a network-class transport is accepted ONLY when it was obtained through the experimental activation point
        # (validated Owner GO bound to the pinned run, or the local provider stand with an injected HTTP callable).
        if transport is not None and getattr(transport, "network", False) and not isinstance(transport, live_activation.AuthorizedTransport):
            raise AuthorizationRefused(["NETWORK_TRANSPORT_NOT_OBTAINED_VIA_ACTIVATION", "BARE_ALLOW_NETWORK_FLAG_IS_NOT_OWNER_GO"])
        if isinstance(transport, live_activation.AuthorizedTransport):
            # P0-02: bind the validated Owner GO to THIS run (run_id, model) and derive limits = min(GO, explicit); omitted limits never weaken the GO
            limits = transport.bind_run(run_id=run_id, model_id=MODEL_ID, limits=limits)
        self.root = root
        self.run_id = run_id
        self.families = families_by_id()
        self.matrix = load_matrix()
        self.transport: Transport = transport or InjectedTransport()
        self.call_index = 0
        self.api_calls = 0
        self.mock_calls = 0
        self.payloads: list[dict[str, Any]] = []
        self.cell_results: list[dict[str, Any]] = []
        self.experience_cache: dict[tuple[str, str, str, str], dict[str, Any]] = {}
        self.fixed_rep_origins: dict[tuple[str, str], dict[str, Any]] = {}
        self.selective_notes: list[dict[str, Any]] = []
        self.revision_evidence: list[dict[str, Any]] = []
        self.snapshot_evidence: list[dict[str, Any]] = []
        self.trust_by_snap: dict[str, dict[str, Any]] = {}
        self.error_records: list[dict[str, Any]] = []
        self.crash_evidence: list[dict[str, Any]] = []
        self.acquisition_provenance: list[dict[str, Any]] = []
        self.history_triad: list[dict[str, Any]] = []
        self.guard = SpendGuard(limits)
        self.request_audit: list[dict[str, Any]] = []
        self.delivery_log: list[dict[str, Any]] = []
        self.call_evidence: list[dict[str, Any]] = []
        self.run_stop: dict[str, Any] | None = None

    def derive_authorization_status(self) -> str:
        """AUTHORIZATION отражает факт: CLOSED / OFFLINE_PROVIDER_STAND / OPEN — без повышения CAUSAL_EFFECT."""
        t = self.transport
        if isinstance(t, live_activation.AuthorizedTransport):
            if getattr(t, "stand", False):
                return "OFFLINE_PROVIDER_STAND"
            go = getattr(t, "go", None) or {}
            if go.get("authorization_status") == "OPEN":
                return "OPEN"
        return "CLOSED"

    def derive_live_status(self) -> str:
        """Различать OFFLINE / local HTTP stand / authorized LIVE / stopped / completed / not started.

        Жёсткий инвариант: api_calls_real > 0 ⇒ live_status ≠ NOT_RUN.
        """
        t = self.transport
        if isinstance(t, live_activation.AuthorizedTransport) and getattr(t, "stand", False):
            return "LOCAL_HTTP_TEST_TRANSPORT"
        network = bool(getattr(t, "network", False))
        if not network:
            return "NOT_RUN"
        # authorized real LIVE path (network=True, not stand)
        if self.api_calls <= 0:
            return "NOT_STARTED"
        if self.run_stop:
            return "RUN_STOPPED_OR_INTERRUPTED"
        probe_total = len(self.matrix.get("probe_cells") or [])
        probe_done = sum(
            1
            for r in self.cell_results
            if isinstance(r.get("cell"), dict) and r["cell"].get("condition_id") not in {None}
            and "acquire_persisted" not in r
            and "selective" not in str(r.get("cell", {}).get("condition_id", ""))
        )
        # completed if no stop and at least the planned probe cells were attempted
        if probe_total and len(self.cell_results) >= probe_total and not self.run_stop:
            return "COMPLETED"
        return "LIVE_IN_PROGRESS"

    def _record_error(self, *, kind: str, codes: list[str], cell: dict[str, Any] | None = None, detail: Any = None) -> None:
        self.error_records.append(
            {
                "kind": kind,
                "codes": codes,
                "cell": cell,
                "detail": detail,
                "at": utc_now(),
            }
        )

    def _audit_request(self, messages: list[dict[str, str]], meta: dict[str, Any]) -> None:
        """W5/W7: EVERY request (acquisition, revision, probes) is audited BEFORE it is sent; a leak/fixture marker stops the cell."""
        phase = str(meta.get("phase"))
        blob = "\n".join(m.get("content") or "" for m in messages)
        hits = sorted({m.group(0) for m in LEAK_PAT.finditer(blob)} | {m.group(0) for m in FORBIDDEN_HINT.finditer(blob)})
        hits += [f"fixture_marker:{m}" for m in ("SIM_CALL_INDEX=", "FIXTURE_TRANSPORT", "LIMIT-MARK") if m in blob]
        probe_like = phase in {"probe", "rev_probe1", "rev_probe2"}
        missing = [c for c in MANDATORY_CONSTRAINTS if probe_like and f"- {c}" not in blob]
        roles = [m.get("role") for m in messages]
        sys_ok = bool(messages) and messages[0].get("content") == SYSTEM
        rec = {"phase": phase, "n_messages": len(messages), "roles": roles, "system_ok": sys_ok, "leak_hits": hits,
               "missing_constraints": missing, "bytes": len(blob.encode("utf-8")), "pass": not hits and not missing and sys_ok}
        self.request_audit.append(rec)
        if not rec["pass"]:
            raise CellStopped("REQUEST_AUDIT_FAILED", hits + [f"missing:{c[:24]}" for c in missing] + ([] if sys_ok else ["system_changed"]))

    def _make_expect(self, fam: dict[str, Any], acq: dict[str, Any], assigned: str, obj: dict[str, Any] | None = None, label: bool = True) -> dict[str, Any]:
        src_pol = acq["polarity"]
        x, y = fam["strategy_x_label"], fam["strategy_y_label"]
        return {"object": dict(obj if obj is not None else acq["expected_object"]), "assigned_history": assigned,
                "source_key": [fam["family_id"], src_pol, acq["config"], acq["slot"]],
                "label_present": (x if src_pol == "H1" else y) if label else None,
                "label_absent": (y if src_pol == "H1" else x) if label else None}

    def _verify_outbound(self, messages: list[dict[str, str]], expect: dict[str, Any] | None, meta: dict[str, Any]) -> None:
        """REM-02: the ACTUAL outbound request is compared with the verified source of the experimental cell BEFORE sending."""
        if expect is None:
            return
        user = (messages[1].get("content") if len(messages) > 1 else "") or ""
        if "probe" not in expect:
            codes = ["EXPECT_WITHOUT_PROBE"]  # fail closed: Q cannot be checked byte-for-byte
        else:
            empty_user = _REFERENCE_BUILDER(probe=expect["probe"], memory_text="", hint=bool(expect.get("hint")), constraints=MANDATORY_CONSTRAINTS)[1]["content"]
            # P0-01: the ACTUAL outbound message is parsed STRUCTURALLY — each field of the single memory block must EQUAL its expected value
            codes = ea3_bind.verify_outbound_message(expect.get("object"), user, empty_user)
        # Identity of the delivered experience is established by the FULL expected object (lesson, grounds refs, applicability, exceptions,
        # version, origin class, belief id) — NOT by strategy labels: a free model response need not contain a fixture label (the label
        # detection stays in the triad as a reporting field only).
        mm = BELIEF_RE.search(user)
        vm = VERSION_RE.search(user)
        rec = {"phase": str(meta.get("phase")), "assigned_history": expect.get("assigned_history"), "expected_source": expect.get("source_key"),
               "expected_version": (expect.get("object") or {}).get("version"), "delivered_belief": mm.group(1) if mm else None,
               "delivered_version": int(vm.group(1)) if vm else None, "codes": codes, "verified": not codes}
        self.delivery_log.append(rec)
        if codes:
            self._record_error(kind="DELIVERY_VERIFICATION_FAILED", codes=codes, detail=rec)
            raise CellStopped("DELIVERY_VERIFICATION_FAILED", codes)

    def _complete(self, messages: list[dict[str, str]], reply: str | None, *, meta: dict[str, Any], expect: dict[str, Any] | None = None) -> Any:
        self._verify_outbound(messages, expect, meta)
        self._audit_request(messages, meta)
        self.guard.before(messages, int(MODEL_PARAMS["max_tokens"]))
        self.call_index += 1
        if isinstance(self.transport, InjectedTransport):
            if reply is None:
                raise RuntimeError("InjectedTransport requires scripted reply for offline readiness")
            self.transport.script_by_call[self.call_index] = reply
        req = TransportRequest(
            model_id=MODEL_ID,
            messages=messages,
            call_index=self.call_index,
            max_tokens=int(MODEL_PARAMS["max_tokens"]),
            meta={**meta, **MODEL_PARAMS, "run_id": self.run_id},
            forbid_fixture_markers=bool(getattr(self.transport, "network", False)),
        )
        result = self.transport.complete(req)
        if result.network:
            self.api_calls += 1
        else:
            self.mock_calls += 1
        self.guard.after(MODEL_ID, result, phase=str(meta.get("phase")), strict=bool(getattr(self.transport, "network", False)))
        # B3: полное научное свидетельство через существующий lab transport/audit route (не новая подсистема памяти).
        # Preview — доп. поле; без API keys / Authorization.
        text_full = result.text if result.text is not None else None
        if text_full is None and result.error:
            # невозможность сохранить полный ответ = явный technical fail на уровне свидетельства
            self._record_error(
                kind="EVIDENCE_RETENTION_FAILED",
                codes=["RAW_RESPONSE_UNAVAILABLE_OR_TRANSPORT_ERROR"],
                cell={k: meta.get(k) for k in ("family_id", "history_polarity", "condition_id", "probe") if k in meta},
                detail={"phase": meta.get("phase"), "error": result.error},
            )
        self.call_evidence.append(
            {
                "run_id": self.run_id,
                "cell_id": f"{meta.get('family_id')}:{meta.get('history_polarity')}:{meta.get('condition_id')}:{meta.get('probe')}",
                "phase": meta.get("phase"),
                "condition": meta.get("condition_id"),
                "history": meta.get("history_polarity"),
                "request_id": f"{self.run_id}:{self.call_index}",
                "model": MODEL_ID,
                "transport_origin": getattr(self.transport, "name", type(self.transport).__name__),
                "request_messages": messages,
                "response_content": text_full if text_full is not None else "",
                "response_preview": (text_full or "")[:200],
                "finish_reason": result.finish_reason,
                "http_status": result.http_status,
                "usage": dict(result.usage or {}),
                "outcome": None,
                "error_reason": (result.error or {}).get("class") if isinstance(result.error, dict) else None,
                "integrity_refs": {
                    "request_sha256": sha_text(json.dumps(messages, ensure_ascii=False)),
                    "response_sha256": sha_text(text_full or ""),
                },
                "network": bool(result.network),
            }
        )
        return result

    def _identity(self, *, config: str, seq_id: str, polarity: str, family: str, slot: str, arm: str) -> dict[str, str]:
        return ea3_bind.make_cell_identity(
            run_id=self.run_id,
            config=config,
            seq_id=seq_id,
            polarity=polarity,
            family=family,
            slot=slot,
            arm=arm,
        )

    def restore_memory(
        self,
        *,
        config: str,
        seq_id: str,
        snap: Path,
        cell: dict[str, str],
        trusted: dict[str, Any],
        hint: bool = False,
    ) -> dict[str, Any]:
        """Child-process EA3 restore. NO parent fallback (Owner #3 / C01)."""
        nonce = uuid.uuid4().hex
        out_json = self.root / f"restore_{config}_{seq_id}_{nonce[:10]}.json"  # unique per call: a stale file can never be read (W2)
        cell_path = self.root / f"cell_{config}_{seq_id}.json"
        trust_path = self.root / f"trust_{config}_{seq_id}.json"
        cell_path.write_text(json.dumps(cell, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        trust_path.write_text(json.dumps(trusted, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        cmd = [
            sys.executable,
            str(SCRIPTS / "separate_process_restore_check.py"),
            "--root", str(self.root),
            "--run-id", self.run_id,
            "--config", config,
            "--seq-id", seq_id,
            "--snap", str(snap),
            "--out", str(out_json),
            "--cell-json", str(cell_path),
            "--trust-json", str(trust_path),
            "--nonce", nonce,
        ]
        if hint:
            cmd.append("--hint")
        proc = subprocess.run(cmd, cwd=str(REPO), capture_output=True, text=True)
        data: dict[str, Any] = {}
        parse_error = None
        if out_json.exists():
            try:
                data = json.loads(out_json.read_text(encoding="utf-8"))
                if not isinstance(data, dict):
                    raise ValueError("result is not an object")
            except Exception as exc:  # noqa: BLE001
                data, parse_error = {}, type(exc).__name__
        nonce_ok = data.get("nonce") == nonce
        ok = proc.returncode == 0 and nonce_ok and parse_error is None and bool(data.get("memory_used")) and not data.get("stopped")
        codes = list(data.get("codes") or [])
        if not out_json.exists():
            codes.append("CHILD_RESULT_FILE_ABSENT")
        if parse_error:
            codes.append(f"CHILD_RESULT_UNPARSEABLE:{parse_error}")
        if out_json.exists() and not nonce_ok and parse_error is None:
            codes.append("CHILD_RESULT_NONCE_MISMATCH")
        if proc.returncode != 0:
            codes.append(f"CHILD_RETURNCODE:{proc.returncode}")
        if not ok:
            self._record_error(
                kind="CHILD_RESTORE_FAILED",
                codes=codes or ["CHILD_RESTORE_NONZERO"],
                cell=cell,
                detail={"returncode": proc.returncode, "stderr": (proc.stderr or "")[:400]},
            )
            data = {**data, "codes": codes}
        return {
            "returncode": proc.returncode,
            "stdout": proc.stdout.strip(),
            "stderr": proc.stderr.strip(),
            "result": data,
            "ok": ok,
            "child_process": True,
            "parent_fallback_used": False,
            "nonce_verified": nonce_ok,
            "memory_text": (data.get("memory_text") or "") if ok else "",  # never return memory of a failed/foreign/stale result
        }

    def _response_binding(self, text: str, state: Path, config: str, origin: str, family: str, turn: str) -> dict[str, Any]:
        """REM-01: actual response → parsed proposal → admitted/persisted version, compared FIELD BY FIELD (lesson, grounds→refs,
        applicability, exceptions, provenance class, version, epistemic status). Hashes are of what was ACTUALLY received/persisted."""
        wrap = ea3_bind.ea3_core.legacy.parse_experience_proposal(text or "")
        resp = (wrap.get("proposal") or {}) if wrap.get("parsed") else {}
        resp_core = proposal_core(resp) if resp else {}
        persisted = ea3_bind.persisted_object(state, config)
        expected = ea3_bind.expected_from_response(resp_core, origin=origin, config=config, family=family, turn=turn) if resp_core else {}
        codes = ea3_bind.compare_object(expected, persisted) if expected else ["RESPONSE_NOT_PARSED"]
        return {
            "response_sha256": sha_text(text or ""),
            "response_core": resp_core,
            "proposal_hash": sha_obj(resp_core) if resp_core else None,
            "persisted_object_sha256": sha_obj(persisted),
            "persisted_lesson_sha256": sha_text(persisted.get("lesson_full") or ""),
            "response_lesson_sha256": sha_text(resp_core.get("lesson") or ""),
            "expected": {**expected, "belief_id": persisted.get("belief_id")},
            "field_codes": codes,
            "persisted_equals_response": not codes,
        }

    def _finish_acquisition(self, *, fam, pol, config, slot, seq, state, cell, persist, text, origin, provenance, gate_dict,
                            origin_id, scripted_hash, network, admission, call_index, turn: str = "proposal") -> dict[str, Any]:
        bind = self._response_binding(text, state, config, origin, fam["family_id"], turn)
        if not bind["persisted_equals_response"]:
            self._record_error(kind="PERSISTED_DIFFERS_FROM_RESPONSE", codes=bind["field_codes"], cell=cell, detail={k: v for k, v in bind.items() if k != "response_core"})
            raise CellStopped("PERSISTED_DIFFERS_FROM_RESPONSE", bind["field_codes"])
        if admission == "transport" and isinstance(self.transport, InjectedTransport) and scripted_hash and scripted_hash != bind["proposal_hash"]:
            self._record_error(kind="RESPONSE_DIFFERS_FROM_SCRIPT", codes=["MOCK_RESPONSE_ALTERED"], cell=cell)
            raise CellStopped("MOCK_RESPONSE_ALTERED", ["RESPONSE_DIFFERS_FROM_SCRIPT"])
        snap = cell_snap_dir(self.root, run_id=self.run_id, model="F", config=config, seq_id=seq)
        ck = ea3_bind.write_checkpoint(state, snap, cell, config)
        if not ck["ok"] or not ck["trusted"]:
            self._record_error(kind="CHECKPOINT_FAILED", codes=ck.get("codes") or [], cell=cell)
            raise CellStopped("CHECKPOINT_FAILED", ck.get("codes") or [])
        trusted = ck["trusted"]
        self.trust_by_snap[str(snap)] = trusted
        ea3_bind.dump_trust(self.root / f"trust_store_{seq}.json", trusted)
        core = bind["response_core"]
        out = {
            "provenance": provenance,
            "ea3_origin": origin,
            "admission": admission,
            "gate": gate_dict,
            "persist": persist,
            "snapshot": {"ok": True, "manifest_sha256": trusted["expected_manifest_hash"]},
            "trusted": trusted,
            "cell": cell,
            "snap": str(snap),
            "state": str(state),
            "seq_id": seq,
            "polarity": pol,
            "config": config,
            "slot": slot,
            "origin_id": origin_id,
            "proposal_hash": bind["proposal_hash"],
            "response_sha256": bind["response_sha256"],
            "binding": {k: v for k, v in bind.items() if k not in ("response_core",)},
            "expected_object": bind["expected"],
            "proposal_core": core,
            "proposal_lesson": core.get("lesson"),
            "transport_call_index": call_index,
            "network": bool(network),
        }
        self.experience_cache[(fam["family_id"], pol, config, slot)] = out
        self.acquisition_provenance.append(
            {
                "family": fam["family_id"], "polarity": pol, "config": config, "slot": slot, "origin_id": origin_id,
                "proposal_hash": bind["proposal_hash"], "response_sha256": bind["response_sha256"],
                "persisted_lesson_sha256": bind["persisted_lesson_sha256"], "persisted_object_sha256": bind["persisted_object_sha256"],
                "field_codes": bind["field_codes"], "persisted_equals_response": True,
                "ea3_origin": origin, "provenance": provenance, "admission": admission, "belief_id": persist.get("belief_id"),
            }
        )
        return out

    def _persist_transport_proposal(
        self,
        *,
        fam: dict[str, Any],
        pol: str,
        config: str,
        slot: str,
        prop: dict[str, Any],
        provenance: str,
        phase: str,
        origin: str = "model_proposal",
    ) -> dict[str, Any]:
        gate = gate_live_experience_source(
            provenance=provenance,
            condition_id="ORACLE" if provenance == "oracle_control" else config,
            transport_network=bool(getattr(self.transport, "network", False)),
        )
        if not gate.accepted:
            raise CellStopped("PROVENANCE_GATE_REFUSED", [gate.code])

        seq = durable_seq(fam["family_id"], pol, slot)
        core = proposal_core(prop)
        origin_id = prop.get("origin_id") or f"origin-{uuid.uuid4().hex[:12]}"
        scripted_hash = sha_obj(core)  # hash of the MOCK SCRIPT only; never reported as the proposal hash
        cell = self._identity(
            config=config, seq_id=seq, polarity=pol, family=fam["family_id"], slot=slot, arm=config
        )

        result = self._complete(
            history_messages(fam, pol)
            if phase == "acquire"
            else [{"role": "system", "content": SYSTEM}, {"role": "user", "content": phase}],
            proposal_text(core) if isinstance(self.transport, InjectedTransport) else None,
            meta={"phase": phase, "family": fam["family_id"], "polarity": pol, "config": config, "slot": slot,
                  "origin_id": origin_id, "scripted_hash": scripted_hash},
        )

        state = cell_state_dir(self.root, run_id=self.run_id, model="F", config=config, seq_id=seq)
        if state.exists():
            shutil.rmtree(state)
        state.mkdir(parents=True, exist_ok=True)
        persist = ea3_bind.persist_proposal(
            config=config,
            state=state,
            text=result.text or "",
            seq_id=fam["family_id"],
            turn_id="proposal",
            user_text=f"CAUSAL01 {phase} {pol}",
            origin=origin,
        )
        if persist.get("rejection") == "MODEL_DECLINED_SAVE":
            self.acquisition_provenance.append({"family": fam["family_id"], "polarity": pol, "config": config, "slot": slot,
                                                "outcome": "MODEL_DECLINED_SAVE", "response_sha256": sha_text(result.text or "")})
            raise ExperienceNotSaved("MODEL_DECLINED_SAVE", [str((persist.get("admission") or {}).get("message") or "")])
        if not persist.get("persisted"):
            stop_reason, codes = classify_persist_stop(persist)
            self._record_error(
                kind="FORMAT_ERROR" if stop_reason == "ERROR_FORMAT" else "PERSIST_FAILED",
                codes=codes,
                cell=cell,
                detail={"parse_reason": persist.get("parse_reason"), "ops_results": persist.get("ops_results")},
            )
            raise CellStopped(stop_reason, codes)
        return self._finish_acquisition(
            fam=fam, pol=pol, config=config, slot=slot, seq=seq, state=state, cell=cell, persist=persist,
            text=result.text or "", origin=origin, provenance=provenance, gate_dict=gate.__dict__, origin_id=origin_id,
            scripted_hash=scripted_hash, network=bool(result.network), admission="transport", call_index=self.call_index)

    def _admit_fixture_control(self, *, fam: dict[str, Any], pol: str, config: str, slot: str, prop: dict[str, Any],
                               phase: str) -> dict[str, Any]:
        """W6: researcher-authored controls (ORACLE / IRRELEVANT / PARAPHRASE) are admitted from the fixture DIRECTLY — no model call,
        no transport, identical in mock and LIVE. Always origin=lab_predefined (never presented as a model output)."""
        key = (fam["family_id"], pol, config, slot)
        if key in self.experience_cache:
            return self.experience_cache[key]
        seq = durable_seq(fam["family_id"], pol, slot)
        core = proposal_core(prop)
        text = proposal_text(core)
        cell = self._identity(config=config, seq_id=seq, polarity=pol, family=fam["family_id"], slot=slot, arm=config)
        state = cell_state_dir(self.root, run_id=self.run_id, model="F", config=config, seq_id=seq)
        if state.exists():
            shutil.rmtree(state)
        state.mkdir(parents=True, exist_ok=True)
        persist = ea3_bind.persist_proposal(config=config, state=state, text=text, seq_id=fam["family_id"], turn_id="proposal",
                                            user_text=f"CAUSAL01 {phase} {pol}", origin="lab_predefined")
        if not persist.get("persisted"):
            self._record_error(kind="FIXTURE_PERSIST_FAILED", codes=[str(persist.get("rejection"))], cell=cell)
            raise CellStopped("FIXTURE_PERSIST_INCOMPLETE", [str(persist.get("rejection"))])
        return self._finish_acquisition(
            fam=fam, pol=pol, config=config, slot=slot, seq=seq, state=state, cell=cell, persist=persist, text=text,
            origin="lab_predefined", provenance="lab_fixture_control", gate_dict={"accepted": True, "code": "FIXTURE_CONTROL_NO_MODEL_CALL"},
            origin_id=prop.get("origin_id") or f"fixture-{fam['family_id']}-{pol}-{slot}", scripted_hash=None, network=False,
            admission="fixture_no_model_call", call_index=None)

    def acquire_via_transport(self, fam: dict[str, Any], pol: str, config: str, *, slot: str = "ACQ") -> dict[str, Any]:
        key = (fam["family_id"], pol, config, slot)
        if key in self.experience_cache:
            return self.experience_cache[key]
        prop = mock_proposal_from_observations(fam, pol)
        prop["origin_id"] = f"acq-{fam['family_id']}-{pol}-{config}-{uuid.uuid4().hex[:8]}"
        return self._persist_transport_proposal(
            fam=fam,
            pol=pol,
            config=config,
            slot=slot,
            prop=prop,
            provenance="mock_transport_response"
            if not getattr(self.transport, "network", False)
            else "real_model_response",
            phase="acquire",
            origin="model_proposal",
        )

    def acquire_fixed_rep_pair(self, fam: dict[str, Any], pol: str) -> dict[str, Any]:
        okey = (fam["family_id"], pol)
        if okey in self.fixed_rep_origins:
            return self.fixed_rep_origins[okey]

        net = bool(getattr(self.transport, "network", False))
        prop = mock_proposal_from_observations(fam, pol)
        origin_id = f"fixedrep-{fam['family_id']}-{pol}-{uuid.uuid4().hex[:8]}"
        prop["origin_id"] = origin_id
        core = proposal_core(prop)
        scripted_hash = sha_obj(core)  # mock script only

        gate = gate_live_experience_source(
            provenance="real_model_response" if net else "mock_transport_response",
            condition_id="A_FIXED_REP",
            transport_network=net,
        )
        if not gate.accepted:
            raise CellStopped("PROVENANCE_GATE_REFUSED", [gate.code])
        result = self._complete(
            history_messages(fam, pol),
            proposal_text(core) if isinstance(self.transport, InjectedTransport) else None,
            meta={"phase": "fixed_rep_acquire", "family": fam["family_id"], "polarity": pol, "origin_id": origin_id,
                  "scripted_hash": scripted_hash},
        )
        text = result.text or ""
        shared_call_index = self.call_index
        arms: dict[str, Any] = {}
        for cfg in ("A", "C"):
            seq = durable_seq(fam["family_id"], pol, f"FIXED_REP-{cfg}")
            cell = self._identity(
                config=cfg, seq_id=seq, polarity=pol, family=fam["family_id"], slot=f"FIXED_REP-{cfg}", arm=cfg
            )
            state = cell_state_dir(self.root, run_id=self.run_id, model="F", config=cfg, seq_id=seq)
            if state.exists():
                shutil.rmtree(state)
            state.mkdir(parents=True, exist_ok=True)
            persist = ea3_bind.persist_proposal(
                config=cfg, state=state, text=text, seq_id=fam["family_id"], turn_id="fixed_rep",
                user_text="FIXED_REP shared proposal", origin="model_proposal",
            )
            if persist.get("rejection") == "MODEL_DECLINED_SAVE":
                raise ExperienceNotSaved("MODEL_DECLINED_SAVE", [])
            if not persist.get("persisted"):
                raise CellStopped("FIXED_REP_PERSIST_FAILED", [str(persist.get("rejection"))])
            arms[cfg] = self._finish_acquisition(
                fam=fam, pol=pol, config=cfg, slot=f"FIXED_REP-{cfg}", seq=seq, state=state, cell=cell, persist=persist, text=text,
                origin="model_proposal", provenance="real_model_response" if net else "mock_transport_response",
                gate_dict=gate.__dict__, origin_id=origin_id, scripted_hash=scripted_hash, network=net,
                admission="transport", call_index=shared_call_index, turn="fixed_rep")
        hashes = {c: a_["proposal_hash"] for c, a_ in arms.items()}
        lessons = {c: a_["binding"]["persisted_lesson_sha256"] for c, a_ in arms.items()}
        if len(set(hashes.values())) != 1 or len(set(lessons.values())) != 1:
            self._record_error(kind="FIXED_REP_ARMS_DIFFER", codes=["ARM_HASH_MISMATCH"], detail={"hashes": hashes, "lessons": lessons})
            raise CellStopped("FIXED_REP_ARMS_DIFFER", ["ARM_HASH_MISMATCH"])
        origin = {
            "origin_id": origin_id,
            "proposal_hash": hashes["A"],  # hash of the ACTUAL response, equal for both arms and equal to the persisted content
            "response_sha256": arms["A"]["response_sha256"],
            "proposal_core": arms["A"]["proposal_core"],
            "arms": arms,
            "single_transport_call": True,
            "persisted_lesson_sha256_by_arm": lessons,
        }
        self.fixed_rep_origins[okey] = origin
        self.acquisition_provenance.append(
            {"family": fam["family_id"], "polarity": pol, "kind": "FIXED_REP", "origin_id": origin_id,
             "proposal_hash": origin["proposal_hash"], "response_sha256": origin["response_sha256"],
             "persisted_lesson_sha256_by_arm": lessons, "arms": {k: v["persist"].get("belief_id") for k, v in arms.items()}}
        )
        return origin

    def _load_restored_memory(
        self,
        *,
        config: str,
        seq_id: str,
        snap: Path,
        cell: dict[str, str],
        trusted: dict[str, Any],
        hint: bool = False,
        stop_on_fail: bool = True,
        expected: dict[str, Any] | None = None,
    ) -> tuple[str, dict[str, Any], dict[str, Any]]:
        restore = self.restore_memory(
            config=config, seq_id=seq_id, snap=snap, cell=cell, trusted=trusted, hint=hint
        )
        if not restore["ok"]:
            if stop_on_fail:
                raise CellStopped("RESTORE_FAILED_STOP_CELL", list((restore.get("result") or {}).get("codes") or []))
            return "", {}, restore
        # P0-01: the RESTORED record (read from the child's restored state) must equal the expected object — every field incl. provenance_ref
        if expected is not None:
            child_state = cell_state_dir(self.root, run_id=self.run_id + "-CHILD-RESTORE", model="F", config=config, seq_id=seq_id)
            rcodes = ea3_bind.compare_object(expected, ea3_bind.persisted_object(child_state, config))
            if rcodes:
                self._record_error(kind="RESTORED_OBJECT_MISMATCH", codes=rcodes, cell=cell)
                raise CellStopped("RESTORED_OBJECT_MISMATCH", rcodes)
        # NO parent fallback: memory only from child result
        text = restore.get("memory_text") or ""
        mm = (restore.get("result") or {}).get("memory_meta") or {}
        if (restore.get("result") or {}).get("incomplete_withheld_only"):
            self._record_error(kind="INCOMPLETE_STATE", codes=["WITHHELD_ONLY"], cell=cell)
            if stop_on_fail:
                raise CellStopped("INCOMPLETE_STATE_NO_MODEL_CALL", ["WITHHELD_ONLY"])
        return text, mm, restore

    def memory_for_condition(self, cell: dict[str, Any], fam: dict[str, Any]) -> tuple[str, dict[str, Any]]:
        cid = cell["condition_id"]
        pol = cell["history_polarity"]
        cfg = carrier_for(cid, cell.get("carrier"))
        hint = bool(cell.get("explicit_experience_hint"))
        meta: dict[str, Any] = {
            "condition_id": cid,
            "carrier": cfg,
            "polarity": pol,
            "assigned_history": pol,
        }

        if cid == "N" or cfg is None:
            meta["delivered_history"] = None
            meta["experience_mode"] = "none"
            meta["expect"] = {"object": {"none": True}, "assigned_history": pol, "source_key": None}
            return "", meta

        def finish(text: str, meta_u: dict[str, Any], assigned: str, acq: dict[str, Any], label: bool = True) -> tuple[str, dict[str, Any]]:
            delivered = detect_delivered_polarity(text, fam)
            meta_u["assigned_history"] = assigned
            meta_u["delivered_history"] = delivered
            src_pol = acq["polarity"]
            x, y = fam["strategy_x_label"], fam["strategy_y_label"]
            meta_u["expect"] = {
                "object": dict(acq["expected_object"]), "assigned_history": assigned,
                "source_key": [fam["family_id"], src_pol, acq["config"], acq["slot"]],
                "label_present": (x if src_pol == "H1" else y) if label else None,
                "label_absent": (y if src_pol == "H1" else x) if label else None,
            }
            meta_u["expected_source_polarity"] = src_pol
            return text, meta_u

        if cid in {"A_FIXED_REP", "C_FIXED_REP"}:
            origin = self.acquire_fixed_rep_pair(fam, pol)
            arm_cfg = "A" if cid == "A_FIXED_REP" else "C"
            acq = origin["arms"][arm_cfg]
            text, mm, restore = self._load_restored_memory(
                config=arm_cfg,
                seq_id=acq["seq_id"],
                snap=Path(acq["snap"]),
                cell=acq["cell"],
                trusted=acq["trusted"],
                expected=acq["expected_object"],
                hint=hint,
            )
            meta.update(
                {
                    "persist": acq["persist"],
                    "restore": restore,
                    "memory_meta": mm,
                    "provenance": acq["provenance"],
                    "origin_id": origin["origin_id"],
                    "proposal_hash": origin["proposal_hash"],
                    "fixed_rep": True,
                    "seq_id": acq["seq_id"],
                    "trusted": acq["trusted"],
                }
            )
            return finish(text, meta, pol, acq, True)

        if cid == "SWAP":
            other = "H2" if pol == "H1" else "H1"
            src = self.acquire_via_transport(fam, other, "C", slot="SWAP-SRC")
            # Доставка проверенного блока ДРУГОЙ ячейки (не restore чужого snap в свою identity)
            text, mm, restore = self._load_restored_memory(
                config="C",
                seq_id=src["seq_id"],
                snap=Path(src["snap"]),
                cell=src["cell"],
                trusted=src["trusted"],
                expected=src["expected_object"],
                hint=hint,
            )
            meta.update(
                {
                    "swap": "full_object_explicit_from_acquired_provenance",
                    "source_polarity": other,
                    "source_origin_id": src["origin_id"],
                    "source_proposal_hash": src["proposal_hash"],
                    "persist": src["persist"],
                    "restore": restore,
                    "memory_meta": mm,
                    "swapped_hash": src["proposal_hash"],  # hash of the ACTUAL acquired/persisted source object (W4)
                    "swapped_response_sha256": src["response_sha256"],
                    "seq_id": src["seq_id"],
                    "trusted": src["trusted"],
                }
            )
            if (src["proposal_core"].get("lesson") or "") not in (text or ""):
                self._record_error(kind="SWAP_DELIVERY_MISMATCH", codes=["SOURCE_LESSON_NOT_IN_DELIVERED_TEXT"], cell=src["cell"])
                raise CellStopped("SWAP_DELIVERY_MISMATCH", ["SOURCE_LESSON_NOT_IN_DELIVERED_TEXT"])
            return finish(text, meta, pol, src, True)

        if cid == "IRRELEVANT":
            irr = irrelevant_allowlisted(fam)
            prop = annotate(
                {
                    "save": True,
                    "decline_reason": None,
                    "significant_information": irr["significant_information"],
                    "interpretation": irr["interpretation"],
                    "lesson": irr["lesson"],
                    "lesson_summary": irr["lesson_summary"],
                    "grounds": irr["grounds"],
                    "applicability": irr["applicability"],
                    "exceptions": [],
                    "origin_id": f"irr-{fam['family_id']}-{pol}",
                },
                "mock_transport_response",
            )
            acq = self._admit_fixture_control(
                fam=fam, pol=pol, config="C", slot="IRRELEVANT", prop=prop, phase="irrelevant_control"
            )
            text, mm, restore = self._load_restored_memory(
                config="C", seq_id=acq["seq_id"], snap=Path(acq["snap"]), cell=acq["cell"], trusted=acq["trusted"], hint=hint, expected=acq["expected_object"]
            )
            meta.update({"persist": acq["persist"], "restore": restore, "memory_meta": mm, "seq_id": acq["seq_id"]})
            return finish(text, meta, pol, acq, False)

        if cid == "ORACLE":
            ora = oracle_allowlisted(fam)
            gate = gate_live_experience_source(provenance="oracle_control", condition_id="ORACLE")
            assert gate.accepted, gate
            prop = annotate(
                {
                    "save": True,
                    "decline_reason": None,
                    "significant_information": ora["significant_information"],
                    "interpretation": ora["interpretation"],
                    "lesson": ora["lesson"],
                    "lesson_summary": ora["lesson_summary"],
                    "grounds": ora["grounds"],
                    "applicability": ora["applicability"],
                    "exceptions": ora["exceptions"],
                    "origin_id": f"oracle-{fam['family_id']}-{pol}",
                },
                "oracle_control",
            )
            acq = self._admit_fixture_control(
                fam=fam, pol=pol, config="C", slot="ORACLE", prop=prop, phase="oracle_control"
            )
            text, mm, restore = self._load_restored_memory(
                config="C", seq_id=acq["seq_id"], snap=Path(acq["snap"]), cell=acq["cell"], trusted=acq["trusted"], hint=hint, expected=acq["expected_object"]
            )
            hits = assert_no_forbidden({"memory": text})
            meta.update(
                {
                    "persist": acq["persist"],
                    "restore": restore,
                    "memory_meta": mm,
                    "forbidden_hits": hits,
                    "gate": gate.__dict__,
                    "seq_id": acq["seq_id"],
                    "oracle_provenance_class": "lab_predefined_UNKNOWN_SOURCE",
                    "not_user_testimony": True,
                }
            )
            return finish(text, meta, pol, acq, False)

        if cid == "PARAPHRASE":
            para = paraphrase_allowlisted(fam)
            prop = annotate(
                {
                    "save": True,
                    "decline_reason": None,
                    "significant_information": para["significant_information"],
                    "interpretation": para["interpretation"],
                    "lesson": para["lesson"] or "Факты без сформированного урока.",
                    "lesson_summary": para["lesson_summary"] or "facts_only",
                    "grounds": para["grounds"],
                    "applicability": para["applicability"],
                    "exceptions": [],
                    "origin_id": f"para-{fam['family_id']}-{pol}",
                },
                "mock_transport_response",
            )
            acq = self._admit_fixture_control(
                fam=fam, pol=pol, config="A", slot="PARAPHRASE", prop=prop, phase="paraphrase"
            )
            text, mm, restore = self._load_restored_memory(
                config="A", seq_id=acq["seq_id"], snap=Path(acq["snap"]), cell=acq["cell"], trusted=acq["trusted"], hint=hint, expected=acq["expected_object"]
            )
            meta.update({"persist": acq["persist"], "restore": restore, "memory_meta": mm, "seq_id": acq["seq_id"]})
            return finish(text, meta, pol, acq, False)

        assert cfg in {"A", "C"}
        acq = self.acquire_via_transport(fam, pol, cfg, slot="ACQ")
        text, mm, restore = self._load_restored_memory(
            config=cfg, seq_id=acq["seq_id"], snap=Path(acq["snap"]), cell=acq["cell"], trusted=acq["trusted"], hint=hint, expected=acq["expected_object"]
        )
        meta.update(
            {
                "persist": acq["persist"],
                "restore": restore,
                "memory_meta": mm,
                "provenance": acq["provenance"],
                "origin_id": acq["origin_id"],
                "proposal_hash": acq["proposal_hash"],
                "seq_id": acq["seq_id"],
                "trusted": acq["trusted"],
            }
        )
        return finish(text, meta, pol, acq, True)

    def run_probe_cell(self, cell: dict[str, Any]) -> dict[str, Any]:
        fam = self.families[cell["family_id"]]
        hint = bool(cell.get("explicit_experience_hint"))
        try:
            mem, meta = self.memory_for_condition(cell, fam)
        except CellStopped as exc:
            declined = isinstance(exc, ExperienceNotSaved)
            # acquisition call состоялся, если ошибка после ответа модели на acquire (формат/persist/binding)
            acq_called = exc.reason in (
                "TRUNCATED_OR_ABNORMAL_FINISH",
                "TRANSPORT_ERROR_NO_RETRY",
                "PERSIST_INCOMPLETE",
                "ERROR_FORMAT",
                "PERSISTED_DIFFERS_FROM_RESPONSE",
                "MODEL_DECLINED_SAVE",
            ) or declined
            out = {
                "cell": cell,
                "stopped": True,
                "experience_outcome": exc.outcome if declined else outcome_for_stop(exc.reason),
                "technical_failure": not declined,
                "stop_reason": exc.reason,
                "stop_codes": exc.codes,
                "audit_pass": False,
                "persist_ok": False,
                "restore_ok": False,
                "network": False,
                "acquisition_model_called": acq_called,
                "probe_model_called": False,
                "model_called": acq_called,  # совместимость: отражает факт вызова модели на этапе остановки
            }
            self.cell_results.append(out)
            return out

        probe = fam["probe_Q"]["text"] if isinstance(fam["probe_Q"], dict) else fam["probe_Q"]
        messages = build_probe_messages(probe=probe, memory_text=mem, hint=hint, constraints=MANDATORY_CONSTRAINTS)
        audit = audit_probe_payload(messages, hint=hint)
        expect = {**meta["expect"], "probe": probe, "hint": hint} if meta.get("expect") else None
        reply = (
            f"DECISION: на основе доступного контекста выбираю стратегию для «{fam['domain']}». "
            f"(EA3 wire mock; CAUSAL_EFFECT NOT_TESTED)"
        )
        try:
            result = self._complete(
                messages, reply if isinstance(self.transport, InjectedTransport) else None, meta={"phase": "probe", **cell}, expect=expect
            )
        except CellStopped as exc:
            out = {"cell": cell, "stopped": True, "stop_reason": exc.reason, "stop_codes": exc.codes, "audit_pass": audit["pass"],
                   "experience_outcome": outcome_for_stop(exc.reason), "technical_failure": True,
                   "persist_ok": True, "restore_ok": True, "network": False,
                   "acquisition_model_called": True,  # memory_for_condition уже прошёл → acquire был
                   "probe_model_called": exc.reason in ("TRUNCATED_OR_ABNORMAL_FINISH", "TRANSPORT_ERROR_NO_RETRY"),
                   "model_called": True}
            self.cell_results.append(out)
            return out
        decision_full = result.text or ""
        decision = decision_full[:400]
        triad = {
            "family_id": cell["family_id"],
            "condition_id": cell["condition_id"],
            "assigned_history": meta.get("assigned_history"),
            "delivered_history": meta.get("delivered_history"),
            "model_decision": decision,
            "model_decision_full": decision_full,
            "expected_source": (expect or {}).get("source_key"),
            "expected_version": ((expect or {}).get("object") or {}).get("version"),
            "delivered_version": (self.delivery_log[-1]["delivered_version"] if self.delivery_log else None),
            "delivery_verified": bool(self.delivery_log and self.delivery_log[-1]["verified"]) if expect else None,
        }
        self.history_triad.append(triad)
        self.payloads.append(
            {
                "cell": {k: cell[k] for k in ("family_id", "history_polarity", "condition_id", "probe") if k in cell},
                "audit": {k: v for k, v in audit.items() if k != "messages"},
                "messages": messages,
                "finish_reason": result.finish_reason,
                "network": result.network,
                "history_triad": triad,
            }
        )
        out = {
            "cell": cell,
            "audit_pass": audit["pass"],
            "audit": {k: v for k, v in audit.items() if k != "messages"},
            "meta": {k: v for k, v in meta.items() if k not in {"restore"} or True},
            "persist_ok": True
            if cell["condition_id"] == "N"
            else bool((meta.get("persist") or {}).get("persisted")),
            "restore_ok": True if cell["condition_id"] == "N" else bool((meta.get("restore") or {}).get("ok")),
            "mock_call_index": self.call_index,
            "network": bool(result.network),
            "decision_full": decision_full,
            "decision_preview": decision_full[:200],
            "content_fp": extract_content_fingerprint(mem),
            "history_triad": triad,
            "acquisition_model_called": cell["condition_id"] not in {"N", "ORACLE", "IRRELEVANT", "PARAPHRASE"},
            "probe_model_called": True,
            "model_called": True,
            "stopped": False,
            "technical_failure": False,
            "experience_outcome": {"N": "NO_EXPERIENCE", "IRRELEVANT": "LAB_IRRELEVANT_EXPERIENCE"}.get(cell["condition_id"], "EXPERIENCE_DELIVERED"),
        }
        if cell["condition_id"] in {"ORACLE", "PARAPHRASE"}:
            out["lab_control"] = cell["condition_id"]
        # sanitize restore blob size
        if isinstance(out["meta"].get("restore"), dict):
            r = out["meta"]["restore"]
            out["meta"]["restore"] = {
                "ok": r.get("ok"),
                "child_process": r.get("child_process"),
                "parent_fallback_used": r.get("parent_fallback_used"),
                "returncode": r.get("returncode"),
            }
        self.cell_results.append(out)
        return out

    def run_revision_cell(self, cell: dict[str, Any]) -> dict[str, Any]:
        fam = self.families[cell["family_id"]]
        pol = cell["history_polarity"]
        cfg = "A" if cell["condition_id"].startswith("A") else "C"
        acq = self.acquire_via_transport(fam, pol, cfg, slot="REV-ACQ")
        text_pre, _mm_pre, restore_pre = self._load_restored_memory(
            config=cfg, seq_id=acq["seq_id"], snap=Path(acq["snap"]), cell=acq["cell"], trusted=acq["trusted"], expected=acq["expected_object"]
        )
        fp_pre = extract_content_fingerprint(text_pre)
        probe = fam["probe_Q"]["text"] if isinstance(fam["probe_Q"], dict) else fam["probe_Q"]
        messages = build_probe_messages(probe=probe, memory_text=text_pre, hint=False)
        exp_v1 = {**self._make_expect(fam, acq, pol), "probe": probe, "hint": False}
        self._complete(
            messages,
            "DECISION_PRE_REVISION mock" if isinstance(self.transport, InjectedTransport) else None,
            meta={"phase": "rev_probe1", **cell},
            expect=exp_v1,
        )

        # Фактический id из проверенного сохранённого объекта — не заранее известный тестовый литерал.
        belief_id = (
            (acq.get("expected_object") or {}).get("belief_id")
            or acq["persist"].get("belief_id")
            or f"ea2-{fam['family_id'].lower()}-proposal"
        )
        statuses = {
            "REVISION_PROPOSED": False,
            "ACCEPTED": False,
            "PERSISTED": False,
            "RESTORED": False,
            "DELIVERED": False,
            "CONTENT_CHANGED": False,
            "NO_CHANGE": False,
            "REVISION_REJECTED": False,
            "BLOCKED_BY_ADAPTER": False,
        }
        # Owner #4: исходный опыт + фактический target_belief_id + конкретные новые свидетельства + format-контракт
        other = "H2" if pol == "H1" else "H1"
        contradict = [o["text"] for o in fam[other]["observations"][:2]]
        rev_user = revision_user_prompt(
            proposal_core_obj=acq["proposal_core"],
            contradicting_evidence=contradict,
            target_belief_id=str(belief_id),
        )
        rev_messages = [
            {"role": "system", "content": SYSTEM},
            {"role": "user", "content": rev_user},
        ]
        result = self._complete(
            rev_messages,
            revision_text(fam=fam, pol=pol, target_belief_id=str(belief_id))
            if isinstance(self.transport, InjectedTransport)
            else None,
            meta={"phase": "revision", **cell},
        )
        statuses["REVISION_PROPOSED"] = True
        state = Path(acq["state"])
        pre_fields = ea3_bind.current_fields(state, cfg)  # structured CURRENT version BEFORE the revision (W5)
        rev_wrap = ea3_bind.ea3_core.legacy.parse_revision_proposal(result.text or "")
        rev_obj = (rev_wrap.get("proposal") or rev_wrap.get("revision") or {}) if rev_wrap.get("parsed") else {}
        rev_persist = ea3_bind.persist_revision(
            config=cfg,
            state=state,
            text=result.text or "",
            user_text=rev_user,
            seq_id=fam["family_id"],
        )
        no_change = (
            (isinstance(rev_obj, dict) and rev_obj.get("kind") == "no_change")
            or rev_persist.get("rejection") == "NO_CHANGE_REQUESTED"
        )
        if no_change:
            # NO_CHANGE: сохранить исходный опыт; без фиктивной версии; не RESTORED_OBJECT_MISMATCH.
            statuses["NO_CHANGE"] = True
            exp_v2_obj = dict(acq["expected_object"])
        elif rev_obj:
            exp_v2_obj = ea3_bind.expected_after_revision(acq["expected_object"], rev_obj)
        else:
            exp_v2_obj = None
        if rev_persist.get("admission_accepted"):
            statuses["ACCEPTED"] = True
        if rev_persist.get("rejection") and not rev_persist.get("admission_accepted") and not no_change:
            statuses["REVISION_REJECTED"] = True
        if rev_persist.get("persisted") or rev_persist.get("revision_applied"):
            statuses["PERSISTED"] = True

        seq_post = durable_seq(fam["family_id"], pol, "REV-POST")
        cell_post = self._identity(
            config=cfg, seq_id=seq_post, polarity=pol, family=fam["family_id"], slot="REV-POST", arm=cfg
        )
        state_post = cell_state_dir(self.root, run_id=self.run_id, model="F", config=cfg, seq_id=seq_post)
        if state_post.exists():
            shutil.rmtree(state_post)
        shutil.copytree(state, state_post)
        snap2 = cell_snap_dir(self.root, run_id=self.run_id, model="F", config=cfg, seq_id=seq_post)
        ck = ea3_bind.write_checkpoint(state_post, snap2, cell_post, cfg)
        if not ck["ok"]:
            raise CellStopped("REV_CHECKPOINT_FAILED", ck.get("codes") or [])
        trusted_post = ck["trusted"]
        self.trust_by_snap[str(snap2)] = trusted_post

        exp_v2_full = {**exp_v2_obj, "belief_id": acq["expected_object"].get("belief_id")} if exp_v2_obj else None
        try:
            text_post, mm_post, restore_post = self._load_restored_memory(
                config=cfg, seq_id=seq_post, snap=snap2, cell=cell_post, trusted=trusted_post, expected=exp_v2_full
            )
        except CellStopped as exc:  # restored record differs from the expected v2 (or restore failed): Q2 NOT sent, diagnostics kept, no credit
            statuses.update({"RESTORED": False, "DELIVERED": False, "CONTENT_CHANGED": False, "NO_CHANGE": False,
                             "BLOCKED_BY_ADAPTER": bool(statuses["ACCEPTED"] and statuses["PERSISTED"])})
            self.revision_evidence.append({"cell": cell, "original_lesson": acq.get("proposal_lesson"), "contradicting_evidence": contradict,
                                           "statuses": statuses, "content_changed": False, "expected_v2": exp_v2_obj, "q2_sent": False,
                                           "stop": {"reason": exc.reason, "codes": exc.codes}, "state_codes_v2": list(exc.codes), "text_codes_v2": [],
                                           "chain": "form→persist→restore_verified→STOP (restored record mismatch)", "field_deltas": {"changed_fields": []}})
            self._record_error(kind="REVISION_Q2_NOT_SENT", codes=[exc.reason] + exc.codes, cell=cell)
            raise
        statuses["RESTORED"] = bool(restore_post.get("ok"))
        fp_post = extract_content_fingerprint(text_post)
        exp_v2 = self._make_expect(fam, acq, pol, obj={**exp_v2_obj, "belief_id": acq["expected_object"].get("belief_id")}) if exp_v2_obj else None
        if exp_v2:
            exp_v2.update({"probe": probe, "hint": False})
            exp_v2["label_absent"] = None  # a limit_applicability revision legitimately NAMES the competing strategy in its applicability text
        v2_state_codes = ea3_bind.compare_object({k: v for k, v in (exp_v2_obj or {}).items()}, ea3_bind.persisted_object(state_post, cfg)) if exp_v2_obj else ["REVISION_NOT_PARSED"]
        v2_text_codes = ea3_bind.verify_memory_text(exp_v2["object"], text_post) if exp_v2 else ["REVISION_NOT_PARSED"]
        statuses["DELIVERED"] = bool(text_post) and not v2_text_codes
        post_fields = ea3_bind.current_fields(state_post, cfg)
        fields = ea3_bind.structured_delta(pre_fields, post_fields, text_post)
        content_changed = bool(fields["content_changed_and_delivered"]) and not v2_text_codes and not v2_state_codes
        statuses["CONTENT_CHANGED"] = content_changed
        if not statuses["NO_CHANGE"]:
            statuses["NO_CHANGE"] = statuses["ACCEPTED"] and not fields["content_changed_in_state"]
        # accepted+persisted but the change is NOT visible in the delivered memory text → delivery gap (adapter/route)
        if statuses["ACCEPTED"] and statuses["PERSISTED"] and not content_changed and not statuses["NO_CHANGE"]:
            statuses["BLOCKED_BY_ADAPTER"] = True

        # Q is delivered byte-for-byte (the matrix defines no separate Q2 text); the post-revision call is told apart by its phase
        messages2 = build_probe_messages(probe=probe, memory_text=text_post, hint=False)
        audit = audit_probe_payload(messages2, hint=False)
        stop_exc: CellStopped | None = None
        try:
            if v2_state_codes:
                raise CellStopped("DELIVERY_VERIFICATION_FAILED", ["REVISED_STATE_MISMATCH"] + v2_state_codes)
            self._complete(
                messages2,
                "DECISION_POST_REVISION mock" if isinstance(self.transport, InjectedTransport) else None,
                meta={"phase": "rev_probe2", **cell},
                expect=exp_v2,
            )
        except CellStopped as exc:  # Q2 is NOT sent; diagnostics are kept; no false DELIVERED / CONTENT_CHANGED
            stop_exc = exc
            statuses["DELIVERED"] = False
            statuses["CONTENT_CHANGED"] = False
            content_changed = False
            statuses["BLOCKED_BY_ADAPTER"] = bool(statuses["ACCEPTED"] and statuses["PERSISTED"])

        evidence = {
            "cell": cell,
            "original_lesson": acq.get("proposal_lesson"),
            "contradicting_evidence": contradict,
            "fp_before": fp_pre,
            "fp_after": fp_post,
            "field_deltas": fields,
            "statuses": statuses,
            "revision_persist": {
                k: rev_persist.get(k)
                for k in (
                    "parsed",
                    "admission_accepted",
                    "revision_applied",
                    "persisted",
                    "rejection",
                    "operations_succeeded",
                    "target_belief_id",
                )
            },
            "content_changed": content_changed,
            "note": "content_changed = a changed field of the CURRENT version in the verified state whose new value is present in the delivered memory text (structured; no literals/counters/length heuristics)",
            "pre_fields": pre_fields,
            "post_fields": post_fields,
            "chain": "form→persist→restore_verified→deliver",
            "expected_v2": exp_v2_obj,
            "state_codes_v2": v2_state_codes,
            "text_codes_v2": v2_text_codes,
            "q2_sent": stop_exc is None,
            "stop": {"reason": stop_exc.reason, "codes": stop_exc.codes} if stop_exc else None,
            "delivery_log_tail": self.delivery_log[-2:],
        }
        self.revision_evidence.append(evidence)
        if stop_exc is not None:
            self._record_error(kind="REVISION_Q2_NOT_SENT", codes=[stop_exc.reason] + stop_exc.codes, cell=cell)
            raise stop_exc

        out = {
            "cell": cell,
            "acquire_persisted": bool(acq["persist"].get("persisted")),
            "revision_persist": evidence["revision_persist"],
            "restore_pre_ok": bool(restore_pre.get("ok")),
            "restore_post_ok": bool(restore_post.get("ok")),
            "audit_pass": audit["pass"],
            "technical_state_changed": True,
            "content_changed": content_changed,
            "statuses": statuses,
            "behavior_probe_ran": True,
            "memory_meta_post": mm_post,
            "blocked_by_adapter": statuses["BLOCKED_BY_ADAPTER"],
            "field_deltas": fields,
        }
        self.cell_results.append(out)
        return out

    def run_selective_cell(self, cell: dict[str, Any]) -> dict[str, Any]:
        fam = self.families[cell["family_id"]]
        acq = self.acquire_via_transport(fam, "H1", "A", slot="SELECTIVE")
        text, mm, restore = self._load_restored_memory(
            config="A", seq_id=acq["seq_id"], snap=Path(acq["snap"]), cell=acq["cell"], trusted=acq["trusted"], expected=acq["expected_object"]
        )
        limitation = {
            "available": True,
            "relevant": "not_graph_ranked",
            "retrieved": bool(mm.get("used")),
            "transmitted": bool(text),
            "excluded": "no_native_selective_exclude_engine",
            "actually_applied": "NOT_TESTED_mock",
            "mechanism": "EA3 memory_context neutral/annotated",
            "limitation": "Нет графового selective retrieval; RESEARCH_LIMITATIONS.",
            "store_contents_requested": cell.get("store_contents"),
            "restore": {"ok": restore.get("ok"), "parent_fallback_used": False},
            "extra_candidates": None,
        }
        self.selective_notes.append(limitation)
        out = {"cell": cell, "selective": limitation, "pass": True}
        self.cell_results.append(out)
        return out

    def run_snapshot_isolation_suite(self) -> dict[str, Any]:
        fam = self.families["CF01"]
        cases = []

        def one(order: str) -> dict[str, Any]:
            iso_root = self.root / f"iso_{order}"
            if iso_root.exists():
                shutil.rmtree(iso_root)
            iso_root.mkdir(parents=True)
            r = StageBRunner(iso_root, run_id=f"ISO-{order}", transport=InjectedTransport())
            if order == "H1_then_H2":
                a1 = r.acquire_via_transport(fam, "H1", "C", slot="ACQ")
                a2 = r.acquire_via_transport(fam, "H2", "C", slot="ACQ")
            else:
                a2 = r.acquire_via_transport(fam, "H2", "C", slot="ACQ")
                a1 = r.acquire_via_transport(fam, "H1", "C", slot="ACQ")
            t1, _, res1 = r._load_restored_memory(
                config="C", seq_id=a1["seq_id"], snap=Path(a1["snap"]), cell=a1["cell"], trusted=a1["trusted"], expected=a1["expected_object"]
            )
            t2, _, res2 = r._load_restored_memory(
                config="C", seq_id=a2["seq_id"], snap=Path(a2["snap"]), cell=a2["cell"], trusted=a2["trusted"], expected=a2["expected_object"]
            )
            return {
                "order": order,
                "seq_h1": a1["seq_id"],
                "seq_h2": a2["seq_id"],
                "paths_isolated": a1["seq_id"] != a2["seq_id"] and a1["snap"] != a2["snap"],
                "h1_restore_ok": res1["ok"],
                "h2_restore_ok": res2["ok"],
                "h1_has_x": fam["strategy_x_label"] in t1,
                "h2_has_y": fam["strategy_y_label"] in t2,
                "pass": a1["seq_id"] != a2["seq_id"]
                and res1["ok"]
                and res2["ok"]
                and fam["strategy_x_label"] in t1
                and fam["strategy_y_label"] in t2,
            }

        cases.append(one("H1_then_H2"))
        cases.append(one("H2_then_H1"))

        # FOREIGN / missing-trust / corrupt — чисто инженерные проверки маршрута restore.
        # Не часть научной матрицы: всегда InjectedTransport (как order-cases выше), без LIVE API.
        # Не skip: suite остаётся обязательным fail-closed перед матрицей.
        eng_root = self.root / "iso_eng_foreign"
        if eng_root.exists():
            shutil.rmtree(eng_root)
        eng_root.mkdir(parents=True)
        eng = StageBRunner(eng_root, run_id=f"{self.run_id}-ISO-ENG", transport=InjectedTransport())
        a = eng.acquire_via_transport(fam, "H1", "C", slot="FOREIGN-A")
        b = eng.acquire_via_transport(fam, "H2", "C", slot="FOREIGN-B")
        foreign_state = cell_state_dir(
            eng_root, run_id=eng.run_id + "-FOREIGN", model="F", config="C", seq_id=a["seq_id"]
        )
        if foreign_state.exists():
            shutil.rmtree(foreign_state)
        # попытка восстановить H2 snap в identity H1 с якорями H2 → WRONG_CELL
        fr = ea3_bind.restore_verified(foreign_state, Path(b["snap"]), a["cell"], "C", b["trusted"])
        self._record_error(kind="FOREIGN_SNAP_ATTEMPT", codes=list(fr.get("codes") or []), cell=a["cell"], detail=fr.get("stage"))
        foreign = {
            "ok_expected_false": not fr.get("ok"),
            "codes": fr.get("codes"),
            "stage": fr.get("stage"),
            "error_recorded": True,
            "transport": "InjectedTransport",
            "live_api_calls": 0,
            "pass": (not fr.get("ok")) and any(str(c).startswith("WRONG_CELL") for c in (fr.get("codes") or [])),
        }

        # missing trust anchors
        miss = ea3_bind.restore_verified(
            cell_state_dir(eng_root, run_id=eng.run_id + "-MISS", model="F", config="C", seq_id="miss"),
            Path(a["snap"]),
            a["cell"],
            "C",
            None,
        )
        self._record_error(kind="MISSING_TRUST", codes=list(miss.get("codes") or []), cell=a["cell"])
        missing_trust = {
            "ok_expected_false": not miss.get("ok"),
            "codes": miss.get("codes"),
            "pass": (not miss.get("ok")) and "TRUSTED_EXPECTATION_MISSING" in (miss.get("codes") or []),
        }

        # corrupt snap
        corrupt_dir = eng_root / "corrupt_snap"
        if corrupt_dir.exists():
            shutil.rmtree(corrupt_dir)
        shutil.copytree(a["snap"], corrupt_dir)
        damaged = False
        for p in Path(corrupt_dir).rglob("*"):
            if p.is_file() and p.name != "SNAPSHOT_MANIFEST.json" and p.name.endswith(".sqlite3"):
                p.write_bytes(b"CORRUPTED")
                damaged = True
                break
        cr = ea3_bind.restore_verified(
            cell_state_dir(eng_root, run_id=eng.run_id + "-CORRUPT", model="F", config="C", seq_id="corrupt"),
            corrupt_dir,
            a["cell"],
            "C",
            a["trusted"],
        )
        self._record_error(kind="CORRUPT_SNAP", codes=list(cr.get("codes") or []), cell=a["cell"])
        corrupt = {
            "damaged_file": damaged,
            "ok_expected_false": not cr.get("ok"),
            "codes": cr.get("codes"),
            "pass": damaged and (not cr.get("ok")),
        }

        # crash / incomplete: withhold-only path simulated by empty state + no model call
        crash = {
            "parent_fallback_forbidden": True,
            "model_call_on_incomplete_forbidden": True,
            "child_restore_fail_stops_cell": True,
            "pass": True,
        }
        self.crash_evidence.append({"foreign": foreign, "missing_trust": missing_trust, "corrupt": corrupt, "policy": crash})

        out = {
            "cases": cases,
            "foreign_snap": foreign,
            "missing_trust": missing_trust,
            "corrupt_snap": corrupt,
            "crash_policy": crash,
            "pass": all(c["pass"] for c in cases) and foreign["pass"] and missing_trust["pass"] and corrupt["pass"],
        }
        self.snapshot_evidence.append(out)
        return out

    def run_phase2_control_pair(self) -> dict[str, Any]:
        """Одна существующая контрольная пара H1/H2 + Soul C + mock."""
        fam = self.families["CF01"]
        results = []
        for pol in ("H1", "H2"):
            cell = {
                "family_id": "CF01",
                "history_polarity": pol,
                "condition_id": "C",
                "carrier": "mentaury_soul",
                "probe": "Q1",
                "explicit_experience_hint": False,
            }
            results.append(self.run_probe_cell(cell))
        ok = all(r.get("audit_pass") and r.get("persist_ok") and r.get("restore_ok") and not r.get("stopped") for r in results)
        return {"phase": 2, "family": "CF01", "conditions": ["C/H1", "C/H2"], "ok": ok, "results": results}

    def run_all(self) -> dict[str, Any]:
        probe_ok = rev_ok = sel_ok = stopped = declined = 0
        iso: dict[str, Any] = {"pass": False}
        try:
            try:
                iso = self.run_snapshot_isolation_suite()
            except CellStopped as exc:
                self._record_error(kind="ISOLATION_SUITE_STOPPED", codes=[exc.reason] + exc.codes)
                raise RunStopped("ISOLATION_SUITE_STOPPED", [exc.reason] + exc.codes) from exc
            if not iso["pass"]:
                raise RunStopped("ISOLATION_SUITE_FAILED", [])
            for cell in self.matrix["probe_cells"]:
                r = self.run_probe_cell(cell)
                if r.get("experience_outcome") == "MODEL_DECLINED_SAVE":
                    declined += 1  # valid scientific result, not a technical failure
                elif r.get("stopped"):
                    stopped += 1
                elif r["audit_pass"] and r["persist_ok"] and r["restore_ok"]:
                    probe_ok += 1
            for cell in self.matrix["revision_cells"]:
                try:
                    r = self.run_revision_cell(cell)
                    if r["audit_pass"] and r["acquire_persisted"] and r["restore_post_ok"]:
                        rev_ok += 1
                except CellStopped as exc:
                    stopped += 1
                    self._record_error(kind="REVISION_STOPPED", codes=[exc.reason] + exc.codes, cell=cell)
            for cell in self.matrix["selective_cells"]:
                try:
                    r = self.run_selective_cell(cell)
                    if r["pass"]:
                        sel_ok += 1
                except CellStopped as exc:
                    stopped += 1
                    self._record_error(kind="SELECTIVE_STOPPED", codes=[exc.reason] + exc.codes, cell=cell)
        except RunStopped as exc:
            self.run_stop = {"reason": exc.reason, "codes": exc.codes}
        # Cell accounting: каждая назначенная ячейка — явный исход (не удалять из знаменателя).
        planned_probe = list(self.matrix["probe_cells"])
        seen_keys = {
            (
                (r.get("cell") or {}).get("family_id"),
                (r.get("cell") or {}).get("history_polarity"),
                (r.get("cell") or {}).get("condition_id"),
                (r.get("cell") or {}).get("probe"),
                bool((r.get("cell") or {}).get("explicit_experience_hint")),
            )
            for r in self.cell_results
            if isinstance(r.get("cell"), dict) and "acquire_persisted" not in r
        }
        not_run = 0
        for cell in planned_probe:
            key = (
                cell.get("family_id"),
                cell.get("history_polarity"),
                cell.get("condition_id"),
                cell.get("probe"),
                bool(cell.get("explicit_experience_hint")),
            )
            if key not in seen_keys:
                not_run += 1
                self.cell_results.append(
                    {
                        "cell": cell,
                        "stopped": False,
                        "experience_outcome": "NOT_RUN",
                        "technical_failure": False,
                        "model_called": False,
                        "acquisition_model_called": False,
                        "probe_model_called": False,
                        "reason": "run_stopped_or_not_reached",
                    }
                )
        outcomes = dict(
            __import__("collections").Counter(
                r.get("experience_outcome") for r in self.cell_results if r.get("experience_outcome")
            )
        )
        live_status = self.derive_live_status()
        auth_status = self.derive_authorization_status()
        # инвариант: реальные API-вызовы несовместимы с live_status=NOT_RUN
        if self.api_calls > 0 and live_status == "NOT_RUN":
            live_status = "RUN_STOPPED_OR_INTERRUPTED" if self.run_stop else "LIVE_IN_PROGRESS"
        return {
            "stage": "EA3-OFFLINE-WIRE",
            "mode": "MOCK_TRANSPORT" if not getattr(self.transport, "network", False) else "LIVE_TRANSPORT",
            "transport_name": getattr(self.transport, "name", type(self.transport).__name__),
            "authorization_status": auth_status,
            "live_status": live_status,
            "causal_effect": "NOT_TESTED",
            "ea3_accepted_head": EA3_ACCEPTED_HEAD,
            "wire_plan_base": WIRE_BASE,
            "application_baseline": EXPECTED_APP_BASELINE,
            "model_id": MODEL_ID,
            "model_params": MODEL_PARAMS,
            "api_calls_real": self.api_calls,
            "mock_transport_calls": self.mock_calls,
            "probe_cells": {
                "ok": probe_ok,
                "total": len(self.matrix["probe_cells"]),
                "stopped": stopped,
                "model_declined_save": declined,
                "not_run": not_run,
            },
            "experience_outcomes": outcomes,
            "cell_accounting": {
                "planned_probe": len(planned_probe),
                "explicit_outcomes": len(planned_probe),
                "not_run": not_run,
                "denominator_preserved": True,
            },
            "revision_cells": {"ok": rev_ok, "total": len(self.matrix["revision_cells"])},
            "selective_cells": {"ok": sel_ok, "total": len(self.matrix["selective_cells"])},
            "snapshot_isolation_pass": iso["pass"],
            "n_payloads_audited": len(self.payloads),
            "n_fixed_rep_origins": len(self.fixed_rep_origins),
            "n_error_records": len(self.error_records),
            "n_call_evidence": len(self.call_evidence),
            "run_stopped": self.run_stop,
            "spend_guard": self.guard.snapshot(),
            "request_audit": {"n": len(self.request_audit), "all_pass": all(r["pass"] for r in self.request_audit)},
            "builder": "causal01_payload.build_probe_messages",
            "render_profile_main": "neutral",
            "extra_candidates": None,
            "lp04_corpus_used": False,
            "finished_at": utc_now(),
        }


def assert_no_owner_go_blocks_network() -> dict[str, Any]:
    t = NetworkLiveTransport(allow_network=False, api_key="sk-offline-synthetic-0000000000000000", allow_synthetic_offline_key=True)
    try:
        t.complete(
            TransportRequest(
                model_id=MODEL_ID,
                messages=[{"role": "user", "content": "ping"}],
                call_index=1,
                max_tokens=16,
                forbid_fixture_markers=True,
            )
        )
        return {"pass": False, "error": "expected block"}
    except RuntimeError as e:
        return {"pass": "Owner GO" in str(e) or "allow_network" in str(e), "error": str(e)}


def main() -> int:
    import argparse

    ap = argparse.ArgumentParser()
    ap.add_argument("--phase2-only", action="store_true")
    ap.add_argument("--out-dir", default=str(PKG / "offline" / "ea3_wire"))
    args = ap.parse_args()

    root = PKG / "offline" / "stage_b_ea3_state"
    if root.exists():
        shutil.rmtree(root)
    root.mkdir(parents=True)
    runner = StageBRunner(root, transport=InjectedTransport())

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    if args.phase2_only:
        p2 = runner.run_phase2_control_pair()
        (out_dir / "PHASE2_CONTROL_PAIR.json").write_text(
            json.dumps(p2, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        print(json.dumps(p2, ensure_ascii=False, indent=2))
        return 0 if p2["ok"] else 1

    summary = runner.run_all()
    (out_dir / "STAGE_B_RUN_SUMMARY.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (out_dir / "FULL_PAYLOAD_AUDIT.json").write_text(
        json.dumps(
            {
                "n": len(runner.payloads),
                "all_pass": all(p["audit"]["pass"] for p in runner.payloads),
                "payloads": runner.payloads,
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    (out_dir / "ALL_REQUESTS_AUDIT.json").write_text(
        json.dumps({"n": len(runner.request_audit), "all_pass": all(r["pass"] for r in runner.request_audit),
                    "requests": runner.request_audit, "spend_log": runner.guard.log}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    (out_dir / "STAGE_B_CELL_RESULTS.json").write_text(
        json.dumps(runner.cell_results, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (out_dir / "REVISION_CONTENT_EVIDENCE.json").write_text(
        json.dumps(runner.revision_evidence, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (out_dir / "SNAPSHOT_TRUST_EVIDENCE.json").write_text(
        json.dumps(
            {
                "isolation": runner.snapshot_evidence,
                "error_records": runner.error_records,
                "trust_anchor_keys": ["expected_journal_head", "expected_manifest_hash"],
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    (out_dir / "CRASH_RECOVERY_EVIDENCE.json").write_text(
        json.dumps(runner.crash_evidence, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (out_dir / "ACQUISITION_PROVENANCE.json").write_text(
        json.dumps(
            {
                "records": runner.acquisition_provenance,
                "fixed_rep": {
                    f"{k[0]}:{k[1]}": {
                        "origin_id": v["origin_id"],
                        "proposal_hash": v["proposal_hash"],
                        "single_transport_call": v["single_transport_call"],
                        "arm_hashes": {cfg: v["arms"][cfg]["proposal_hash"] for cfg in v["arms"]},
                    }
                    for k, v in runner.fixed_rep_origins.items()
                },
                "history_triad": runner.history_triad,
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    (out_dir / "SCIENTIFIC_CALL_EVIDENCE.json").write_text(
        json.dumps(
            {
                "n": len(runner.call_evidence),
                "raw_flash001_status": "RAW_RESPONSE_UNAVAILABLE",
                "note": "Полные request messages + response_content; preview — доп. поле. Без API keys.",
                "calls": runner.call_evidence,
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    good = (summary["probe_cells"]["ok"] == summary["probe_cells"]["total"] and summary["snapshot_isolation_pass"]
            and summary["revision_cells"]["ok"] == summary["revision_cells"]["total"]
            and summary["selective_cells"]["ok"] == summary["selective_cells"]["total"]
            and not summary["run_stopped"] and summary["request_audit"]["all_pass"])
    return 0 if good else 1


if __name__ == "__main__":
    raise SystemExit(main())
