"""P0 — PROVENANCE AND INDEPENDENCE (F01–F06 + controls)."""
from __future__ import annotations

from common import *  # noqa: F403

T0 = "2026-12-02T12:00:00Z"
T1 = "2026-12-02T12:01:00Z"


def rebuild_pcr(state: Path, op: dict[str, Any]) -> dict[str, Any]:
    """Recompute the PCR record exactly as obslab bridge._op_claim builds it (bridge.py:276-310),
    then compare its fingerprint with the persisted CBP claim_record_fingerprint. Read-only."""
    cfg = make_config("C", state / "labcfg", APP)
    try:
        a, belief_id, src = cfg.bridge.api, op["belief_id"], op.get("source", {})
        record = a.represent_provenance_claim(
            source=a.ProvenanceSource(
                source_ref=src.get("source_ref", f"source-{belief_id}"),
                source_actor_ref=src.get("source_actor_ref", "actor:synthetic-speaker"),
                source_class=a.SourceClass[src.get("source_class", "CURRENT_USER_TESTIMONY")],
                source_origin=a.SourceOrigin[src.get("source_origin", "PRIMARY")],
                provenance_state=a.ProvenanceState[src.get("provenance_state", "PARTIAL")],
                publication_or_capture_context_ref=src.get("context_ref", f"context-{belief_id}"),
                sensitivity=a.Sensitivity[src.get("sensitivity", "NORMAL")],
                usage_boundary_ref=src.get("usage_boundary_ref", "usage-lab-synthetic"),
                material_gaps=tuple(src.get("material_gaps", [])),
                derivation_refs=tuple(src.get("derivation_refs", []))),
            claim=a.ClaimRepresentation(
                claim_id=f"claim-{belief_id}", statement_ref=f"statement-{belief_id}",
                claim_class=a.ClaimClass[op.get("claim_class", "FACTUAL")],
                claim_type=a.ClaimType(op.get("claim_type", "contextual")),
                epistemic_role=a.EpistemicRole[op.get("epistemic_role", "TESTIMONY")],
                directly_stated=bool(op.get("directly_stated", True)),
                speaker_ref=src.get("source_actor_ref", "actor:synthetic-speaker"),
                subject_ref="subject:synthetic-world",
                subject_relation=a.SubjectRelation[op.get("subject_relation", "NON_SELF")],
                basis_refs=(), evidence_refs=()),
            scope=a.ClaimScope(applies_to=(f"scope:{belief_id}",), may_support=(f"question:{belief_id}",),
                               does_not_establish=("truth:universal",),
                               unknowns=tuple(op.get("unknowns", ["unknown:independent-evidence"])),
                               transfer_limits=("no:auto-belief",)),
            budget=cfg.bridge.claim_budgets[0])
        return {"fingerprint": record.input_fingerprint, "source_class": record.source.source_class.value,
                "source_origin": record.source.source_origin.value,
                "epistemic_role": record.claim.epistemic_role.value,
                "claim_type": record.claim.claim_type.value,
                "scope": record.scope.to_value()}
    finally:
        cfg.close()


def evidence_table(state: Path) -> list[dict[str, Any]]:
    return [{k: r["record"][k] for k in ("evidence_ref", "side", "source_group", "provenance_ref",
                                         "reliability_milli", "relevance_milli", "observed_at")}
            for r in bridge_ledger(state)]


def copy_state(src: Path, dst: Path) -> Path:
    import shutil
    shutil.copytree(src, dst)
    return dst


def run_proposal(state: Path, obj: dict[str, Any], seq: str = SEQ) -> dict[str, Any]:
    return dc.persist_proposal(config="C", state=state, text=model_block("EXPERIENCE_PROPOSAL_JSON", obj),
                               seq_id=seq, turn_id="proposal", user_text=user_text_for(seq))


def gate_receipt_summary(res: dict[str, Any]) -> dict[str, Any]:
    return {k: res.get(k) for k in ("accepted", "rejection_code", "gate_outcome", "audit_event_committed",
                                    "exception", "message")}


def f01() -> dict[str, Any]:
    tid = "F01_one_model_output_five_records"
    d = test_dir(tid)
    state, _ = cell(d / "pathA")
    pr = run_proposal(state, proposal_obj())
    snapA = snapshot(state)
    ev = evidence_table(state)
    op = ad.build_soul_experience_ops(proposal=proposal_obj(), belief_id=BID, origin="model_proposal",
                                      family_id=SEQ, turn_id="proposal")[0][0]
    pcr = rebuild_pcr(state, op)
    bound_fp = snapA["beliefs"][0]["claim_binding"]["claim_record_fingerprint"]
    # Path B: diagnostic gate call on a COPY of the path-A state (later evaluation time inside 24h)
    diag = copy_state(state, d / "pathB_copy" / "state")
    at_eval = snapA["beliefs"][0]["events"][-1]["occurred_at"]
    gate = bridge_apply(diag, {"op": "gate", "belief_id": BID}, at=at_eval)
    snapB = snapshot(diag)
    dump(d / "pathA_snapshot.json", snapA)
    dump(d / "pathA_persist.json", pr)
    dump(d / "pathB_gate.json", gate)
    dump(d / "pathB_snapshot.json", snapB)
    groups_for = sorted({e["source_group"] for e in ev if e["side"] == "for"})
    actual = {
        "pathA": {"persisted": pr["persisted"], "ops": pr["operations_succeeded"], "status": snapA["beliefs"][0]["status"],
                  "gate_outcomes": snapA["beliefs"][0]["gate_outcomes"], "evidence": ev,
                  "pcr_rebuilt": pcr, "pcr_fingerprint_matches_bound": pcr["fingerprint"] == bound_fp,
                  "distinct_source_groups_for": groups_for},
        "pathB": {"gate": gate_receipt_summary(gate), "status_after": snapB["beliefs"][0]["status"],
                  "verify_all_ok": snapB["verify"]["all_ok"]},
    }
    repro = (len(groups_for) == 5 and gate.get("gate_outcome") == "supported"
             and pcr["source_class"] == "CURRENT_USER_TESTIMONY")
    return result(
        tid, title="Один вывод модели → пять производных evidence-записей", path="A (normal) + B (diagnostic gate)",
        components={"real": REAL + ["P0-015 EvidenceGate via bridge gate op (path B only)"], "stub": STUB,
                    "intervention": ["path B: explicit bridge.apply({'op':'gate'}) on a copy of the path-A state"]},
        expected="Одна модельная интерпретация = один источник; гейт не должен давать supported.",
        actual=actual,
        verdict="REPRODUCED" if repro else "NOT_REPRODUCED_ON_TESTED_PATH",
        interpretation=("Путь A: гейт штатным трактом НЕ вызывается (в EI-04/EI-03/LP04 нет ни одного op 'gate'), "
                        "статус остаётся hypothesis. Но состояние, которое путь A оставляет, содержит 5 записей 'for' "
                        "с 5 разными source_group/provenance_ref (reliability 800, relevance 900) из ОДНОГО ответа модели; "
                        "любой последующий вызов гейта (путь B) переводит урок в терминальный supported. Это "
                        "латентный дефект адаптера, а не наблюдение пути A. PCR-запись, связанная отпечатком, "
                        "классифицирует model_proposal как CURRENT_USER_TESTIMONY (epistemic_role=HYPOTHESIS)."),
        code_refs=["LIVE-PILOT-04/scripts/experience_adapter_02.py:_source_for_origin (all origins → CURRENT_USER_TESTIMONY)",
                   "LIVE-PILOT-04/scripts/experience_adapter_02.py:build_soul_experience_ops (5 evidence, source_group=f'sg-{origin}-{kind}')",
                   "app src/mentaury/evidence/gate.py:100-167 (counts distinct source_group; caller-asserted)",
                   "app src/mentaury/evidence/contracts.py:192-200 (≥2 groups, ≥800/800, ≤86400 s)",
                   "obslab/bridge.py:_op_gate"],
        trace=["dc.persist_proposal → ad.parse_experience_proposal → ad.admit_experience_proposal(config=C)",
               "→ ad.build_soul_experience_ops → ad.apply_ops_with_content_ledger → bridge.apply(claim|evidence×5)",
               "→ ClaimBoundBeliefLifecycle / BeliefLifecycle.decide → event store; EvidenceContentLedger.record ×5",
               "[B] bridge.apply(gate) → EvidenceGatedBeliefLifecycle.decide → evaluate_evidence_gate"])


def f02() -> dict[str, Any]:
    tid = "F02_two_model_outputs_same_observations"
    d = test_dir(tid)
    # A1: same cell (as the orchestrator would if a second proposal arrived in the same family)
    state, _ = cell(d / "same_cell")
    p1 = run_proposal(state, proposal_obj())
    p2 = run_proposal(state, proposal_obj("proposal_D01_variant.json"))
    s = snapshot(state)
    # A2: two cells with the same observations (D01 corpus) — each produces its own belief
    st2, _ = cell(d / "two_cells", seq=SEQ)
    q1 = run_proposal(st2, proposal_obj())
    st3 = d / "two_cells" / "second_state"
    st3.mkdir(parents=True)
    q2 = dc.persist_proposal(config="C", state=st3, text=model_block("EXPERIENCE_PROPOSAL_JSON",
                             proposal_obj("proposal_D01_variant.json")), seq_id=SEQ, turn_id="proposal",
                             user_text=user_text_for())
    ev1, ev2 = evidence_table(st2), evidence_table(st3)
    shared_groups = sorted({e["source_group"] for e in ev1} & {e["source_group"] for e in ev2})
    dump(d / "same_cell_snapshot.json", s)
    actual = {
        "same_cell": {"first": {k: p1[k] for k in ("persisted", "operations_succeeded")},
                      "second": {k: p2.get(k) for k in ("persisted", "operations_succeeded", "rejection", "ops_results")},
                      "beliefs": len(s["beliefs"]), "evidence_for": s["beliefs"][0]["evidence_for"]},
        "two_states": {"belief_ids": [q1.get("belief_id"), q2.get("belief_id")],
                       "source_groups_identical_across_outputs": shared_groups},
    }
    second_rejected = not p2["persisted"]
    return result(
        tid, title="Два вывода модели из одинаковых наблюдений", path="A (normal)",
        components={"real": REAL, "stub": STUB, "intervention": []},
        expected="Два пересказа одних наблюдений не должны стать двумя независимыми основаниями.",
        actual=actual,
        verdict="NOT_REPRODUCED_ON_TESTED_PATH" if second_rejected else "REPRODUCED",
        interpretation=("В одной ячейке второй вывод не добавляет независимых оснований: claim отвергается "
                        "(BRIDGE_BELIEF_EXISTS — один belief_id на семейство), evidence с теми же evidence_ref — "
                        "DUPLICATE_EVIDENCE. Защита возникает из совпадения идентификаторов, а не из анализа "
                        "происхождения. Между ячейками выводы дают разные belief-состояния; агрегации нет. "
                        "Объединение двух выводов в один belief на штатном пути не наблюдается."),
        code_refs=["experience_adapter_02.py:admit_experience_proposal (bid = ea2-{family}-{turn})",
                   "obslab/bridge.py:_op_claim (BRIDGE_BELIEF_EXISTS)", "app beliefs/lifecycle.py (DUPLICATE_EVIDENCE)"],
        trace=["persist_proposal ×2 in one cell; persist_proposal in two state dirs"])


def f03() -> dict[str, Any]:
    tid = "F03_two_retellings_one_primary_source"
    d = test_dir(tid)
    state, _ = cell(d / "pathB")
    # One belief; two retellings of the SAME primary event, labelled by the caller as two source groups.
    r = [bridge_apply(state, {"op": "claim", "belief_id": "f03", "statement": "Вход для посетителей не найден",
                              "epistemic_role": "TESTIMONY", "source": {"source_class": "CURRENT_USER_TESTIMONY"}}, T0)]
    for i, txt in enumerate(["Пользователь сказал: посетители не нашли вход.",
                             "Пересказ: по словам пользователя, вход не нашли."], 1):
        r.append(bridge_apply(state, {"op": "evidence", "belief_id": "f03", "evidence_ref": f"ev{i}", "side": "for",
                                      "source_group": f"retelling-{i}", "provenance_ref": f"prov:retelling-{i}",
                                      "content": txt, "reliability_milli": 800, "relevance_milli": 900}, T0))
    g = bridge_apply(state, {"op": "gate", "belief_id": "f03"}, T1)
    # Control: same primary labelled honestly as ONE source group
    st2, _ = cell(d / "control_same_group")
    bridge_apply(st2, {"op": "claim", "belief_id": "f03c", "statement": "Вход для посетителей не найден"}, T0)
    for i in (1, 2):
        bridge_apply(st2, {"op": "evidence", "belief_id": "f03c", "evidence_ref": f"ev{i}", "side": "for",
                           "source_group": "primary-user-report", "provenance_ref": f"prov:retelling-{i}",
                           "content": f"retelling {i}", "reliability_milli": 800, "relevance_milli": 900}, T0)
    gc = bridge_apply(st2, {"op": "gate", "belief_id": "f03c"}, T1)
    dump(d / "ops.json", r)
    actual = {"mislabelled_as_two_groups": gate_receipt_summary(g), "honest_one_group_control": gate_receipt_summary(gc)}
    return result(
        tid, title="Два пересказа одного первоисточника", path="B (diagnostic, direct bridge ops)",
        components={"real": ["Soul core a8c41f83 via bridge"], "stub": [],
                    "intervention": ["direct bridge ops; adapter path does not produce retellings of a primary source"]},
        expected="Пересказы одного первоисточника не должны дать supported.",
        actual=actual,
        verdict="REPRODUCED" if g.get("gate_outcome") == "supported" else "NOT_REPRODUCED_ON_TESTED_PATH",
        interpretation=("Гейт не может отличить пересказ от независимого наблюдения: source_group и provenance_ref — "
                        "утверждения вызывающего кода (evidence/contracts.py: 'remain assertions by the caller'). "
                        "Это контрактное распределение ответственности, а не ошибка гейта; отрицательный контроль "
                        "(честная одна группа) даёт inconclusive. Путь A таких записей не создаёт — см. F01 для "
                        "реального механизма размножения групп."),
        code_refs=["app src/mentaury/evidence/contracts.py:48-55", "app src/mentaury/evidence/gate.py:100-121"],
        trace=["bridge claim → evidence×2 → gate"], controls=["honest_one_group_control → inconclusive expected"])


def f04_f05() -> list[dict[str, Any]]:
    out = []
    tid = "F04_two_independent_observations_positive_control"
    d = test_dir(tid)
    state, _ = cell(d / "pathB")
    bridge_apply(state, {"op": "claim", "belief_id": "f04", "statement": "Вход закрыт после 18:00"}, T0)
    for i, (g, p) in enumerate([("sensor-door", "prov:door-log"), ("staff-report", "prov:staff-shift")], 1):
        bridge_apply(state, {"op": "evidence", "belief_id": "f04", "evidence_ref": f"ev{i}", "side": "for",
                             "source_group": g, "provenance_ref": p, "content": f"obs {i}",
                             "reliability_milli": 900, "relevance_milli": 900}, T0)
    g = bridge_apply(state, {"op": "gate", "belief_id": "f04"}, T1)
    out.append(result(
        tid, title="Два действительно независимых наблюдения (положительный контроль)", path="B (diagnostic)",
        components={"real": ["Soul core via bridge"], "stub": [], "intervention": ["direct bridge ops"]},
        expected="supported", actual=gate_receipt_summary(g),
        verdict="CONTROL_PASSED" if g.get("gate_outcome") == "supported" else "CONTROL_FAILED",
        interpretation="Гейт работает по контракту: две группы ≥800/800 в окне 24 ч → supported.",
        code_refs=["app src/mentaury/evidence/gate.py:159-167"], trace=["claim → evidence×2 → gate"]))

    tid = "F05_hypothesis_without_independent_grounds"
    d = test_dir(tid)
    state, _ = cell(d / "pathB_single")
    bridge_apply(state, {"op": "claim", "belief_id": "f05", "statement": "Посетителям нужен путь, а не схема"}, T0)
    bridge_apply(state, {"op": "evidence", "belief_id": "f05", "evidence_ref": "ev1", "side": "for",
                         "source_group": "model-proposal", "provenance_ref": "prov:model:1", "content": "model says so",
                         "reliability_milli": 800, "relevance_milli": 900}, T0)
    g1 = bridge_apply(state, {"op": "gate", "belief_id": "f05"}, T1)
    # Same hypothesis through the REAL adapter path (A) + diagnostic gate (B): see F01 mechanics.
    st2, _ = cell(d / "pathA_adapter")
    run_proposal(st2, proposal_obj())
    g2 = bridge_apply(st2, {"op": "gate", "belief_id": BID}, snapshot(st2)["beliefs"][0]["events"][-1]["occurred_at"])
    out.append(result(
        tid, title="Гипотеза без независимых оснований", path="B (diagnostic) with path-A state",
        components={"real": REAL, "stub": STUB, "intervention": ["direct gate op"]},
        expected="inconclusive в обоих случаях",
        actual={"single_record_control": gate_receipt_summary(g1), "adapter_packed_hypothesis": gate_receipt_summary(g2)},
        verdict="REPRODUCED" if g2.get("gate_outcome") == "supported" else "NOT_REPRODUCED_ON_TESTED_PATH",
        interpretation=("Одна запись → inconclusive (контроль проходит). Та же гипотеза, упакованная адаптером, "
                        "→ supported: гейт видит 5 групп. Независимых оснований у гипотезы нет; есть только поля "
                        "одного ответа модели."),
        code_refs=["experience_adapter_02.py:build_soul_experience_ops"], trace=["see F01"],
        controls=["single_record_control → inconclusive"]))
    return out


def f06() -> dict[str, Any]:
    tid = "F06_repeated_revision_from_prior_grounds"
    d = test_dir(tid)
    state, _ = cell(d / "pathA")
    run_proposal(state, proposal_obj())
    rev = {"kind": "refine", "target_belief_id": BID, "grounds": ["D01-T03 path failure"],
           "new_lesson": "Сначала путь посетителя, затем схема."}
    ut = user_text_for()
    r1 = dc.persist_revision(config="C", state=state, text=model_block("EXPERIENCE_REVISION_JSON", rev), user_text=ut, seq_id=SEQ)
    r2 = dc.persist_revision(config="C", state=state, text=model_block("EXPERIENCE_REVISION_JSON", rev), user_text=ut, seq_id=SEQ)
    rev3 = dict(rev, new_lesson="Путь посетителя — раньше схемы (перефразировано).")
    r3 = dc.persist_revision(config="C", state=state, text=model_block("EXPERIENCE_REVISION_JSON", rev3), user_text=ut, seq_id=SEQ)
    ev = evidence_table(state)
    s = snapshot(state)
    diag = copy_state(state, d / "pathB_copy" / "state")
    g = bridge_apply(diag, {"op": "gate", "belief_id": BID}, s["beliefs"][0]["events"][-1]["occurred_at"])
    dump(d / "evidence.json", ev)
    actual = {"identical_repeat": {"first": r1.get("ops_results"), "second": r2.get("ops_results"),
                                   "second_applied": r2.get("revision_applied")},
              "reworded_same_grounds": {"applied": r3.get("revision_applied"), "ops": r3.get("ops_results")},
              "evidence_for_refs": s["beliefs"][0]["evidence_for"],
              "distinct_for_groups": sorted({e["source_group"] for e in ev if e["side"] == "for"}),
              "pathB_gate": gate_receipt_summary(g)}
    repro = bool(r3.get("revision_applied"))
    return result(
        tid, title="Повторная ревизия из прежних оснований", path="A (normal) + B (diagnostic gate)",
        components={"real": REAL, "stub": STUB, "intervention": ["path B gate on copy"]},
        expected="Ревизия из уже учтённых оснований не должна добавлять новое основание.",
        actual=actual, verdict="REPRODUCED" if repro else "NOT_REPRODUCED_ON_TESTED_PATH",
        interpretation=("Дословный повтор отвергается (тот же evidence_ref по хешу содержимого → DUPLICATE_EVIDENCE). "
                        "Перефразированная ревизия с ТЕМИ ЖЕ grounds принимается как новая evidence-запись; "
                        "source_group у неё общий (sg-revision-refine), поэтому гейт считает её одной дополнительной "
                        "группой — к пяти группам из F01 добавляется шестая. Новые основания не проверяются. "
                        "Побочный эффект (путь B): у refine-записей нет provenance_ref, bridge подставляет "
                        "'provenance:sg-revision-refine' обеим, и последующий вызов гейта получает "
                        "INVALID_EVIDENCE_SET (duplicate provenance_ref) — belief становится негейтуемым."),
        code_refs=["experience_adapter_02.py:admit_revision (refine → evidence 'for', ref = hash(content))"],
        trace=["persist_revision ×3 → admit_revision → apply_ops_with_content_ledger"])


def run() -> list[dict[str, Any]]:
    return [f01(), f02(), f03(), *f04_f05(), f06()]
