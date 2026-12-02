#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Происхождение опыта для CAUSAL-01 Stage B.

Структурное разделение (не только поиск строк):
- synthetic_fixture / offline_helper — офлайн-заготовки Stage A;
- mock_transport_response — ответ InjectedTransport (готовность без API);
- real_model_response — будущий LIVE ответ модели;
- oracle_control — разрешён только в условии ORACLE;
- admitted_experience — после успешного admission EI-04.

LIVE-маршрут принимает только mock_transport_response | real_model_response
(и oracle_control при condition_id=ORACLE).
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Literal

Provenance = Literal[
    "synthetic_fixture",
    "offline_helper",
    "mock_transport_response",
    "real_model_response",
    "oracle_control",
    "admitted_experience",
    "lab_predefined_control",
]

LIVE_ADMISSIBLE: frozenset[str] = frozenset(
    {"mock_transport_response", "real_model_response", "admitted_experience"}
)
ORACLE_ADMISSIBLE: frozenset[str] = frozenset({"oracle_control", "lab_predefined_control"})
REJECT_IN_MAIN_LIVE: frozenset[str] = frozenset(
    {"synthetic_fixture", "offline_helper"}
)


@dataclass(frozen=True)
class ProvenanceGateResult:
    accepted: bool
    code: str
    provenance: str
    condition_id: str | None = None
    message: str = ""


def gate_live_experience_source(
    *,
    provenance: str,
    condition_id: str | None = None,
    transport_network: bool | None = None,
) -> ProvenanceGateResult:
    """Исполняемый гейт: offline fixtures не входят в основной LIVE-маршрут."""
    cond = (condition_id or "").upper()
    if provenance in REJECT_IN_MAIN_LIVE:
        return ProvenanceGateResult(
            False,
            "OFFLINE_FIXTURE_REJECTED_FROM_LIVE",
            provenance,
            cond or None,
            "Офлайн/синтетический fixture не допускается в основной LIVE-маршрут",
        )
    if provenance in ORACLE_ADMISSIBLE:
        if cond != "ORACLE" and not cond.endswith("_ORACLE"):
            return ProvenanceGateResult(
                False,
                "ORACLE_OUTSIDE_CONTROL",
                provenance,
                cond or None,
                "Oracle/lab_predefined только в контроле ORACLE",
            )
        return ProvenanceGateResult(True, "ORACLE_CONTROL_OK", provenance, cond)
    if provenance in LIVE_ADMISSIBLE:
        if transport_network is True and provenance == "mock_transport_response":
            return ProvenanceGateResult(
                False,
                "MOCK_PROVENANCE_ON_NETWORK",
                provenance,
                cond or None,
                "mock_transport_response недопустим при network=true",
            )
        return ProvenanceGateResult(True, "LIVE_ADMISSIBLE", provenance, cond or None)
    return ProvenanceGateResult(
        False,
        "UNKNOWN_PROVENANCE",
        provenance,
        cond or None,
        f"Неизвестное provenance={provenance!r}",
    )


def annotate(obj: dict[str, Any], provenance: Provenance) -> dict[str, Any]:
    out = dict(obj)
    meta = dict(out.get("origin_meta") or {})
    meta["provenance"] = provenance
    out["origin_meta"] = meta
    return out
