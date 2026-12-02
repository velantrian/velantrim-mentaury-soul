"""P0 — DURABILITY AND INTEGRITY (D01–D08).

Crashes are REAL process terminations (os._exit(137)) injected at a precise point of the real call chain
by wrapping a function in a child process (fault-injection = diagnostic intervention). Corruptions are
explicit edits of artifacts on disk (diagnostic intervention). Detection is observed on the REAL read path
used by the orchestrator (restore_cell → memory_block → build_messages) and, separately, by the bridge's
R0/R1 verifier (which the read path does not call).
"""
from __future__ import annotations

import shutil
import subprocess

from common import *  # noqa: F403


def child(code: str, *args: str) -> subprocess.CompletedProcess:
    pre = "import sys,os;sys.path.insert(0,os.getcwd());from common import *;"
    return subprocess.run([sys.executable, "-B", "-c", pre + code, *args], capture_output=True, text=True,
                          cwd=str(Path(__file__).parent), env=os.environ.copy())


def persist_cmd() -> str:
    return ("st=Path(sys.argv[1]);"
            "pr=dc.persist_proposal(config='C',state=st,text=model_block('EXPERIENCE_PROPOSAL_JSON',proposal_obj()),"
            "seq_id=SEQ,turn_id='proposal',user_text=user_text_for());print('PERSIST',pr.get('persisted'))")


def read_path(state: Path, snap: Path | None = None) -> dict[str, Any]:
    out: dict[str, Any] = {}
    if snap is not None:
        try:
            out["restore"] = dc.restore_cell(state, snap) if snap.exists() else {"error": "NO_SNAPSHOT"}
        except Exception as exc:  # noqa: BLE001
            out["restore"] = {"exception": f"{type(exc).__name__}: {exc}"}
    try:
        msgs, meta, mem = t05_messages(state)
        out["delivered"] = True
        out["memory_meta"] = meta["memory_meta"]
        out["user_message"] = msgs[1]["content"]
    except Exception as exc:  # noqa: BLE001
        out["delivered"] = False
        out["exception"] = f"{type(exc).__name__}: {str(exc)[:300]}"
    try:
        out["bridge_verify_all_ok"] = snapshot(state)["verify"]["all_ok"]
    except Exception as exc:  # noqa: BLE001
        out["bridge_verify_all_ok"] = f"EXC {type(exc).__name__}: {str(exc)[:200]}"
    return out


def brief(rp: dict[str, Any]) -> dict[str, Any]:
    u = rp.get("user_message", "")
    return {k: v for k, v in {
        "restore": rp.get("restore"), "delivered": rp.get("delivered"), "exception": rp.get("exception"),
        "bridge_verify_all_ok": rp.get("bridge_verify_all_ok"),
        "lesson_full_null_in_lab_content": '"lesson_full": null' in u,
        "lab_content_present": "LAB EVIDENCE CONTENT" in u, "soul_context_present": "SOUL CONTEXT" in u,
        "evidence_for_count_line": next((ln.split("|")[2].strip() for ln in u.splitlines() if "belief ea2-d01" in ln), None),
    }.items() if v is not None}


def d01() -> dict[str, Any]:
    tid = "D01_crash_between_bridge_apply_and_ledger"
    d = test_dir(tid)
    state, snap = cell(d)
    # Wrap EvidenceContentLedger.record so that the FIRST call terminates the process before writing.
    code = ("import os as _o;_orig=ad.EvidenceContentLedger.record\n"
            "def _crash(self,*a,**k):\n    print('CRASH_POINT reached',flush=True);_o._exit(137)\n"
            "ad.EvidenceContentLedger.record=_crash\nexec(sys.argv[2])")
    proc = child(code, str(state), persist_cmd())
    rp = read_path(state, snap)  # orchestrator: next call restores (no snapshot) and renders live state
    dump(d / "child.txt", proc.stdout + proc.stderr)
    dump(d / "messages.txt", rp.get("user_message", ""))
    actual = {"child_rc": proc.returncode, "lab_ledger_exists": (state / "lab_evidence_content.jsonl").exists(),
              "bridge_input_ledger_rows": len(bridge_ledger(state)), **brief(rp)}
    repro = proc.returncode == 137 and rp.get("delivered") and actual["lesson_full_null_in_lab_content"]
    return result(tid, title="Остановка между bridge.apply() и записью в EvidenceContentLedger", path="A (fault-injected)",
                  components={"real": REAL, "stub": STUB, "intervention": ["os._exit(137) at first EvidenceContentLedger.record"]},
                  expected="Неполное состояние обнаруживается и не доставляется модели.", actual=actual,
                  verdict="REPRODUCED" if repro else "NOT_REPRODUCED_ON_TESTED_PATH",
                  interpretation=("Soul уже содержит claim и первое evidence, lab-ledger — нет. Снимка нет (persist не "
                                  "завершился), оркестратор фиксирует NO_SNAPSHOT и затем всё равно строит память из "
                                  "живого каталога ячейки: модели уходит урок с lesson_full/grounds/applicability = null "
                                  "без пометки о неполноте. R0/R1 проходят — ядро целостно; рассогласование между ядром "
                                  "и lab-ledger никем не проверяется. Оговорка: в EI-04 новый запуск создаёт новый run_dir; "
                                  "дефект проявляется при продолжении в том же каталоге ячейки."),
                  code_refs=["experience_adapter_02.py:apply_ops_with_content_ledger (apply → record, no transaction)",
                             "EI-04 orchestrator.py:218-230 (NO_SNAPSHOT → memory_block on live state)"],
                  trace=["child: persist_proposal → bridge.apply(claim) → bridge.apply(evidence) → ledger.record ✗ exit 137",
                         "parent: restore_cell? (no snapshot) → memory_block → build_messages"])


def d02() -> dict[str, Any]:
    tid = "D02_crash_after_journal_before_snapshot"
    d = test_dir(tid)
    state, snap = cell(d)
    code = ("import os as _o\nexec(sys.argv[2])\n"
            "open(sys.argv[3],'a').write(json.dumps({'event':'admission_proposal','persisted':True})+'\\n')\n"
            "print('CRASH_POINT after journal',flush=True);_o._exit(137)")
    proc = child(code, str(state), persist_cmd(), str(d / "EVIDENCE.jsonl"))
    rp = read_path(state, snap)
    dump(d / "child.txt", proc.stdout + proc.stderr)
    actual = {"child_rc": proc.returncode, "journal_says_persisted": (d / "EVIDENCE.jsonl").exists(),
              "snapshot_exists": snap.exists(), **brief(rp)}
    return result(tid, title="Остановка после записи в журнал, до snapshot_cell", path="A (fault-injected)",
                  components={"real": REAL, "stub": STUB, "intervention": ["os._exit(137) after journal append"]},
                  expected="Рассогласование «журнал: persisted / снимка нет» обнаруживается.", actual=actual,
                  verdict="REPRODUCED" if rp.get("delivered") and not snap.exists() else "NOT_REPRODUCED_ON_TESTED_PATH",
                  interpretation=("Журнал EVIDENCE фиксирует persisted=true, снимка нет; чтение не сверяет журнал со "
                                  "снимком: NO_SNAPSHOT лишь записывается в restore_meta, затем используется живое "
                                  "(здесь полное) состояние. Данные не теряются, но граница DURABLE_STATE_BOUNDARY "
                                  "фактически не соблюдается и не проверяется."),
                  code_refs=["EI-04 orchestrator.py:504-517 (journal append, then snapshot_cell)",
                             "EI-04 orchestrator.py:218-224"],
                  trace=["persist_proposal → journal append → exit 137 → restore? → memory_block"])


def _good_cell(d: Path) -> tuple[Path, Path]:
    state, snap = cell(d)
    dc.persist_proposal(config="C", state=state, text=model_block("EXPERIENCE_PROPOSAL_JSON", proposal_obj()),
                        seq_id=SEQ, turn_id="proposal", user_text=user_text_for())
    dc.snapshot_cell(state, snap)
    return state, snap


def d03() -> dict[str, Any]:
    tid = "D03_missing_evidence_body"
    d = test_dir(tid)
    state, snap = _good_cell(d / "lab_ledger_row_removed")
    rows = (snap / "lab_evidence_content.jsonl").read_text("utf-8").splitlines()
    (snap / "lab_evidence_content.jsonl").write_text("\n".join(r for r in rows if "lesson_full" not in r) + "\n", "utf-8")
    rp1 = read_path(state, snap)
    st2, sn2 = _good_cell(d / "bridge_input_ledger_removed")
    (sn2 / "labcfg" / "evidence_input_ledger.jsonl").unlink()
    rp2 = read_path(st2, sn2)
    g = bridge_apply(st2, {"op": "gate", "belief_id": BID}, snapshot(st2)["beliefs"][0]["events"][-1]["occurred_at"])
    dump(d / "messages_lab_row_removed.txt", rp1.get("user_message", ""))
    actual = {"lab_ledger_row_removed": brief(rp1), "bridge_input_ledger_removed": {**brief(rp2), "diagnostic_gate": g}}
    return result(tid, title="Отсутствующее тело evidence", path="A read path (+B gate)",
                  components={"real": REAL, "stub": STUB, "intervention": ["edit snapshot files on disk"]},
                  expected="Отсутствие тела обнаруживается до доставки.", actual=actual,
                  verdict="REPRODUCED" if rp1.get("delivered") and brief(rp1)["lesson_full_null_in_lab_content"] else
                  "NOT_REPRODUCED_ON_TESTED_PATH",
                  interpretation=("Удалённое тело lesson_full в lab-ledger молча превращается в null в контексте модели; "
                                  "ядро (R0/R1) это не видит, так как хранит только digest. Удалённый input-ledger моста "
                                  "не мешает доставке, но делает belief негейтуемым (BridgeError при gate) — "
                                  "обнаружение есть только на пути гейта."),
                  code_refs=["experience_adapter_02.py:render_comparable_experience (by_ref.get → None)",
                             "obslab/bridge.py:_op_gate (missing records → BridgeError)"],
                  trace=["snapshot edit → restore_cell → memory_block"])


def d04() -> dict[str, Any]:
    tid = "D04_corrupted_snapshot"
    d = test_dir(tid)
    out = {}
    # (a) tamper lab-ledger content text but keep its content_sha256
    st, sn = _good_cell(d / "a_ledger_text_tampered")
    p = sn / "lab_evidence_content.jsonl"
    p.write_text(p.read_text("utf-8").replace("Сначала выяснять путь посетителя", "TAMPERED: сразу мигрировать схему"), "utf-8")
    rp = read_path(st, sn)
    out["a_ledger_text_tampered"] = {**brief(rp), "tampered_text_delivered": "TAMPERED" in rp.get("user_message", "")}
    # (b) tamper the statement inside the event-store payload (SQL edit of the snapshot DB)
    st, sn = _good_cell(d / "b_event_payload_tampered")
    db = sqlite_files(sn)[0]
    con = sqlite3.connect(db)
    changed, trigger_refusal, dropped = 0, None, []
    rows = con.execute("select payload_ref, payload_bytes from event_payloads").fetchall()
    for attempt in ("with_core_triggers", "after_dropping_triggers"):
        if attempt == "after_dropping_triggers":
            dropped = [r[0] for r in con.execute("select name from sqlite_master where type='trigger'")]
            for t in dropped:
                con.execute(f'drop trigger "{t}"')
        try:
            for ref, blob in rows:
                if "выяснять".encode() in blob:
                    con.execute("update event_payloads set payload_bytes=? where payload_ref=?",
                                (blob.replace("выяснять".encode(), "ВЫЯСНЯТЬ".encode()), ref))
                    changed += 1
            con.commit()
            break
        except sqlite3.IntegrityError as exc:
            con.rollback()
            trigger_refusal = str(exc)
    con.close()
    rp = read_path(st, sn)
    out["b_event_payload_tampered"] = {"rows_changed": changed, "core_trigger_refusal": trigger_refusal,
                                       "triggers_dropped_by_test": dropped, **brief(rp),
                                       "tampered_text_delivered": "ВЫЯСНЯТЬ" in rp.get("user_message", "")}
    # (c) truncate the sqlite file
    st, sn = _good_cell(d / "c_sqlite_truncated")
    db = sqlite_files(sn)[0]
    db.write_bytes(db.read_bytes()[:2048])
    rp = read_path(st, sn)
    out["c_sqlite_truncated"] = brief(rp)
    repro = out["a_ledger_text_tampered"]["tampered_text_delivered"]
    return result(tid, title="Повреждённый снимок состояния", path="A read path",
                  components={"real": REAL, "stub": STUB, "intervention": ["edit/truncate snapshot files on disk"]},
                  expected="Повреждение обнаруживается до доставки.", actual=out,
                  verdict="REPRODUCED" if repro else "NOT_REPRODUCED_ON_TESTED_PATH",
                  interpretation=("(a) подмена текста в lab-ledger доставляется модели без обнаружения (content_sha256 "
                                  "записан, но не проверяется). (b) ядро отказывает в перезаписи payload SQL-триггером "
                                  "(payload material cannot be rewritten) — положительная находка; если правка сделана "
                                  "в обход триггеров (внешнее редактирование файла), R0/R1 bridge.verify() её "
                                  "обнаруживает (all_ok=false), но путь чтения verify() не вызывает и доставляет "
                                  "подменённое утверждение. (c) усечённый SQLite — громкий отказ (DatabaseError), "
                                  "доставки нет."),
                  code_refs=["experience_adapter_02.py:EvidenceContentLedger.for_belief (no hash check)",
                             "durable_cycle.py:restore_cell (no integrity check)", "obslab/bridge.py:verify (R0/R1)"],
                  trace=["snapshot edit → restore_cell → memory_block; separately bridge.verify"])


def d05() -> dict[str, Any]:
    tid = "D05_checksum_mismatch"
    d = test_dir(tid)
    st, sn = _good_cell(d)
    meta = json.loads((sn / "SNAPSHOT_META.json").read_text())
    p = sn / "lab_evidence_content.jsonl"
    p.write_text(p.read_text("utf-8").replace("гайдов для посетителей", "любых систем"), "utf-8")
    import hashlib
    h = hashlib.sha256()
    for rel in meta["files"]:
        h.update(rel.encode())
        h.update((sn / rel).read_bytes())
    mismatch = h.hexdigest() != meta["content_sha256"]
    rp = read_path(st, sn)
    actual = {"recomputed_differs_from_SNAPSHOT_META": mismatch, "meta_file_after_restore_in_state":
              (st / "SNAPSHOT_META.json").exists(), **brief(rp),
              "altered_applicability_delivered": "любых систем" in rp.get("user_message", "")}
    return result(tid, title="Несовпадение контрольной суммы снимка", path="A read path",
                  components={"real": REAL, "stub": STUB, "intervention": ["edit snapshot file after SNAPSHOT_META"]},
                  expected="restore_cell отказывает при несовпадении content_sha256.", actual=actual,
                  verdict="REPRODUCED" if mismatch and actual["altered_applicability_delivered"] else "NOT_REPRODUCED_ON_TESTED_PATH",
                  interpretation=("snapshot_cell вычисляет и пишет content_sha256, restore_cell его не проверяет и удаляет "
                                  "SNAPSHOT_META.json из восстановленного каталога; изменённая применимость "
                                  "(«любых систем» вместо «гайдов для посетителей») доставляется модели."),
                  code_refs=["durable_cycle.py:snapshot_cell / restore_cell"],
                  trace=["snapshot_cell → edit → restore_cell → memory_block"])


def d06() -> dict[str, Any]:
    tid = "D06_repeated_restore"
    d = test_dir(tid)
    st, sn = _good_cell(d)
    a = read_path(st, sn).get("user_message")
    b = read_path(st, sn).get("user_message")
    snap_unchanged = json.loads((sn / "SNAPSHOT_META.json").read_text())["content_sha256"]
    return result(tid, title="Повторное восстановление", path="A read path",
                  components={"real": REAL, "stub": STUB, "intervention": []},
                  expected="Идемпотентно: одинаковый контекст.", actual={"identical": a == b, "snapshot_meta_sha": snap_unchanged},
                  verdict="CONTROL_PASSED" if a == b else "CONTROL_FAILED",
                  interpretation="Повторный restore идемпотентен (положительный контроль).",
                  code_refs=["durable_cycle.py:restore_cell"], trace=["restore ×2"])


def d07() -> dict[str, Any]:
    tid = "D07_restore_from_other_cell_snapshot"
    d = test_dir(tid)
    st1, sn1 = cell(d, seq="D01")
    st2, sn2 = cell(d, seq="D02")
    other = proposal_obj()
    other.update(lesson="OTHER-CELL-MARK: урок из семейства D02", lesson_summary=None)
    dc.persist_proposal(config="C", state=st2, text=model_block("EXPERIENCE_PROPOSAL_JSON", other), seq_id="D02",
                        turn_id="proposal", user_text=user_text_for("D02"))
    dc.snapshot_cell(st2, sn2)
    restore = dc.restore_cell(st1, sn2)  # wrong snapshot into D01 cell
    msgs, meta, mem = t05_messages(st1, "C", "D01")
    user = msgs[1]["content"]
    dump(d / "messages_D01_with_D02_snapshot.txt", user)
    # revision path control: TARGET_WRONG_CELL
    rr = dc.persist_revision(config="C", state=st1, text=model_block("EXPERIENCE_REVISION_JSON",
                             {"kind": "refine", "target_belief_id": "ea2-d02-proposal", "grounds": ["x"], "new_lesson": "y"}),
                             user_text=user_text_for(), seq_id="D01")
    actual = {"restore": restore, "foreign_lesson_delivered_in_D01": "OTHER-CELL-MARK" in user,
              "foreign_belief_id_in_context": "ea2-d02-proposal" in user, "revision_path_control": rr.get("rejection")}
    return result(tid, title="Восстановление из снимка другой ячейки", path="A (misrouted restore = intervention)",
                  components={"real": REAL, "stub": STUB, "intervention": ["restore_cell(D01 state, D02 snapshot)"]},
                  expected="Чужой снимок отвергается на восстановлении или чтении.", actual=actual,
                  verdict="REPRODUCED" if actual["foreign_lesson_delivered_in_D01"] else "NOT_REPRODUCED_ON_TESTED_PATH",
                  interpretation=("restore_cell и memory_block не сверяют ячейку: опыт D02 доставляется в D01. Путь ревизии "
                                  "имеет проверку TARGET_WRONG_CELL, путь чтения — нет. В штатном оркестраторе пути "
                                  "снимков вычисляются из одной функции, поэтому неверная маршрутизация — гипотетический "
                                  "сбой (ошибка конфигурации, ручное копирование), а не наблюдение LP05."),
                  code_refs=["durable_cycle.py:restore_cell/memory_block", "durable_cycle.py:persist_revision (TARGET_WRONG_CELL)"],
                  trace=["persist D02 → snapshot → restore into D01 → memory_block"])


def d08() -> dict[str, Any]:
    tid = "D08_stale_snapshot_after_prohibition"
    d = test_dir(tid)
    st, sn = _good_cell(d)
    # (1) Is there any deletion/revocation operation in the adapter or durable cycle? (static census)
    import inspect
    names = [n for n in dir(ad) + dir(dc) if any(k in n.lower() for k in ("delete", "revoke", "redact", "forget", "erase"))]
    # (2) Later prohibition arrives as a user message with a retention marker: only blocks NEW writes.
    rr = dc.persist_revision(config="C", state=st, text=model_block("EXPERIENCE_REVISION_JSON",
                             {"kind": "refute", "target_belief_id": BID, "grounds": ["user revoked consent"],
                              "contradiction_statement": "Пользователь запретил использовать этот урок"}),
                             user_text="[[RETENTION:FORBIDDEN]] больше не используй этот опыт", seq_id=SEQ)
    rp = read_path(st, sn)
    # (3) DIAGNOSTIC: core supports EvidenceRecord.revoked; attach a revoked record via bridge and re-render
    g = bridge_apply(st, {"op": "evidence", "belief_id": BID, "evidence_ref": "ev-revoked-1", "side": "for",
                          "source_group": "sg-revoked", "content": "revoked body", "reliability_milli": 800,
                          "relevance_milli": 900, "revoked": True}, snapshot(st)["beliefs"][0]["events"][-1]["occurred_at"])
    actual = {"deletion_ops_in_adapter_or_cycle": [n for n in names if not n.startswith("_")],
              "prohibition_as_revision": {"rejection": rr.get("rejection")},
              "old_lesson_still_delivered": proposal_obj()["lesson"] in rp.get("user_message", ""),
              "revoked_flag_supported_by_core_attach": g.get("accepted"),
              "snapshot_still_restorable": rp.get("delivered")}
    return result(tid, title="Устаревший снимок после запрета использования", path="A (+B attach revoked)",
                  components={"real": REAL, "stub": STUB, "intervention": ["bridge evidence op with revoked=True"]},
                  expected="После запрета сведения не доставляются, снимок не реактивирует их.", actual=actual,
                  verdict="NOT_TESTABLE_WITH_CURRENT_CONTRACT",
                  interpretation=("В адаптере и durable_cycle нет операции удаления/отзыва; запрет, пришедший позже, "
                                  "блокирует только новые записи (FORBIDDEN_MARKER), а ранее сохранённый урок и снимок "
                                  "продолжают доставляться. Ядро знает флаг revoked (учитывается гейтом), но рендер и "
                                  "lab-ledger его не используют; P0-010 redaction мостом не подключён. Контракта отзыва "
                                  "на тракте опыта нет — испытание «реактивации запрещённого» не может быть поставлено "
                                  "честно; зафиксирована отсутствующая возможность."),
                  code_refs=["experience_adapter_02.py:retention_check (write-time only)", "app src/mentaury/evidence/contracts.py (revoked)"],
                  trace=["persist → snapshot → prohibited revision → restore → memory_block"])


def run() -> list[dict[str, Any]]:
    return [d01(), d02(), d03(), d04(), d05(), d06(), d07(), d08()]
