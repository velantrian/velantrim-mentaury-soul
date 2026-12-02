"""Independent, local fixtures for PR 234. Soul storage and bridge are real.

Network is prohibited externally by offline_guard.py. Only temporary synthetic
cells are used. The output is JSON so the verdicts can be compared mechanically.
"""
from __future__ import annotations

import ast
import copy
import inspect
import json
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
import textwrap
from unittest.mock import patch

repo, out = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
pkg = repo / 'sandbox/experiments/EXPERIENCE-ADAPTER-03-REMEDIATION'
sys.path.insert(0, str(pkg / 'tests'))
import regression as G
import routes as R
from ea3_bridge import RemedBridge
from transport import InjectedTransport

core, dl = R.core, R.dl
rt = R.HeadRoute()
out.mkdir(parents=True, exist_ok=True)
results = {}
neutral = lambda limit=200_000, reserve=8192: dl.DeliveryPolicy(limit, max_tokens=reserve, render_profile='neutral')


def seed(name, *, config='C', lesson=None, checkpoint=False):
    cell = R.make_cell(out / 'cells' / name, config)
    obj = R.proposal() if lesson is None else R.proposal(lesson=lesson, lesson_summary=None)
    result = rt.persist_proposal(cell, obj)
    assert result['persisted'], result
    if checkpoint:
        assert rt.checkpoint(cell)['ok']
    return cell


def assembled(cell, *, ctx=None, policy=None, extras=None):
    return dl.assemble_request(cell.state, cell.config, cell.cell, ctx or dl.ContextFacts(), policy or neutral(),
                               seq_id=cell.seq, phase='T05_transfer', turn_id=R.turn_id(cell.seq, 4), session='S2',
                               request_id='independent', extra_candidates=extras, now=R.T0)


def msg(a):
    return ((a.get('payload') or {}).get('messages') or [{}, {}])[1].get('content', '')


def entries(cell):
    return core.inspect_state(cell.state, cell.config)['beliefs']


def activate(cell, path, ident=None, expected=None):
    if expected is None:  # ISOLATING VARIANT: self-pin (manifest head) so downstream gates are exercised instead of TRUSTED_EXPECTATION_MISSING
        try:
            expected = json.loads((cell.snap / dl.MANIFEST).read_text())['manifest']['journal_head']
        except Exception:
            expected = None
    return dl.restore_verified(path, cell.snap, ident or cell.cell, cell.config, expected)


def remanifest(cell, fn):
    mf = cell.snap / dl.MANIFEST
    obj = json.loads(mf.read_text())
    fn(obj['manifest'])
    obj['manifest_sha256'] = core.sha(core.canon(obj['manifest']))
    mf.write_text(json.dumps(obj))


cell = seed('snapshot', checkpoint=True)
journal_head = core.Journal03(cell.state).head()
variants = {
    'same': cell.cell,
    'foreign_run': {**cell.cell, 'run_id': 'RUN-B'},
    'foreign_cell': {**cell.cell, 'seq_id': 'D02'},
    'foreign_polarity': {**cell.cell, 'polarity': 'H2'},
}
results['snapshot_basics'] = {k: activate(cell, cell.state.with_name(k), v) for k, v in variants.items()}
results['snapshot_basics']['foreign_config'] = dl.restore_verified(cell.state.with_name('conf'), cell.snap,
                                                                  cell.cell, 'A')
results['snapshot_basics']['wrong_expected_head'] = activate(cell, cell.state.with_name('stale'), expected='sha256:wrong')
results['snapshot_basics']['right_expected_head'] = activate(cell, cell.state.with_name('fresh'), expected=journal_head)
stale = seed('stale-snapshot', checkpoint=True)
v1 = core.Journal03(stale.state).head()
assert rt.persist_revision(stale, G.rev('R02'))['persisted']
v2 = core.Journal03(stale.state).head()
old = stale.state.with_name('old-snapshot-target')
results['snapshot_stale_same_cell'] = {'head_changed': v1 != v2,
    'without_expected_head': activate(stale, old),
    'with_expected_head': activate(stale, stale.state.with_name('pinned-target'), expected=v2),
    'restored_older_version': (entries(R.Cell(old, stale.snap, stale.cell, stale.config, stale.seq)).get(R.BID, {}).get('current', {}).get('version') if old.exists() else 'TARGET_NOT_CREATED_RESTORE_REFUSED')}
relabeled = {**cell.cell, 'run_id': 'RUN-B'}
remanifest(cell, lambda m: m.update(cell=relabeled))
results['snapshot_relabel_self_hash'] = activate(cell, cell.state.with_name('relabeled'), relabeled)
results['snapshot_relabel_wrong_trusted_head'] = activate(cell, cell.state.with_name('relabeled-pinned'), relabeled, 'sha256:other')
# Unlisted normal extra file is refused. A filename treated as SQLite metadata is different.
(cell.snap / 'unexpected.txt').write_text('synthetic extra file')
results['snapshot_extra_file'] = activate(cell, cell.state.with_name('extra-file-target'), relabeled)
(cell.snap / 'unexpected.txt').unlink()
(cell.snap / 'unlisted.sqlite3-wal').write_text('synthetic, deliberately not a SQLite WAL')
aux_target = cell.state.with_name('extra-aux-target')
results['snapshot_extra_aux'] = {'restore': activate(cell, aux_target, relabeled),
                                 'extra_copied': (aux_target / 'unlisted.sqlite3-wal').exists()}

# Construct consistent manifests for local synthetic copies only. Never open production material.
dbcell = seed('sqlite-integrity', checkpoint=True)
dbfile = next(dbcell.snap.rglob('mentaury_state.sqlite3'))
with sqlite3.connect(dbfile) as db:
    db.execute('DROP TRIGGER payload_material_cannot_be_rewritten')
    rid = db.execute('SELECT payload_ref FROM event_payloads LIMIT 1').fetchone()[0]
    db.execute('UPDATE event_payloads SET payload_bytes=? WHERE payload_ref=?', (b'{}', rid))
remanifest(dbcell, lambda m: m.update(files=dl._files(dbcell.snap)))
results['sqlite_rehashed_corruption'] = activate(dbcell, dbcell.state.with_name('mutated-db'))

fs_cell = seed('staging', checkpoint=True)
target = fs_cell.state.with_name('staging-target')
target.mkdir()
(target / 'old.txt').write_text('must survive failed restore')
rename = Path.rename
def fail_publication(self, other):
    if self.name.endswith('.restore-tmp'):
        raise OSError('synthetic filesystem error during final publication')
    return rename(self, other)
with patch.object(Path, 'rename', fail_publication):
    try:
        final = activate(fs_cell, target)
    except OSError as err:
        final = {'exception': type(err).__name__}
results['snapshot_failed_publication'] = {'result': final, 'previous_state_preserved': (target / 'old.txt').exists()}

# Only synthetic sibling paths and benign bytes in this local control.
path_cell = seed('file-boundary', checkpoint=True)
local_fixture = out/'synthetic-adjacent.txt'
local_fixture.write_text('synthetic bytes in the scratch output directory')
link = path_cell.snap/'linked-fixture.txt'
link.symlink_to(local_fixture)
remanifest(path_cell, lambda m: m.update(files=dl._files(path_cell.snap)))
link_target = path_cell.state.with_name('link-copy')
results['snapshot_file_link'] = {'restore': activate(path_cell, link_target),
                                 'linked_content_copied': (link_target/'linked-fixture.txt').is_file(),
                                 'copy_is_symlink': (link_target/'linked-fixture.txt').is_symlink()}
link.unlink()
remanifest(path_cell, lambda m: m.update(files=dl._files(path_cell.snap)))
remanifest(path_cell, lambda m: m['files'].update({'../synthetic-adjacent.txt':'invalid'}))
results['snapshot_outside_relative_name'] = activate(path_cell, path_cell.state.with_name('relative-name'))
remanifest(path_cell, lambda m: m.update(files=dl._files(path_cell.snap)))
with patch.object(shutil,'copytree',wraps=shutil.copytree) as copytree:
    real_copytree = copytree._mock_wraps
    def add_file_after_precheck(src,dst,*args,**kw):
        if src == path_cell.snap:
            (src/'post-precheck-extra.txt').write_text('local timing control')
        return real_copytree(src,dst,*args,**kw)
    copytree.side_effect = add_file_after_precheck
    race_target = path_cell.state.with_name('after-check')
    raced = activate(path_cell, race_target)
results['snapshot_post_precheck_mutation'] = {'restore':raced,
    'unlisted_file_copied':(race_target/'post-precheck-extra.txt').exists()}

wal_cell = seed('open-wal')
sqlite = next(wal_cell.state.rglob('mentaury_state.sqlite3'))
with sqlite3.connect(sqlite) as reader:
    reader.execute('PRAGMA journal_mode=WAL')
    reader.execute('BEGIN')
    reader.execute('SELECT COUNT(*) FROM event_payloads').fetchone()
    assert rt.persist_revision(wal_cell,G.rev('R02'))['persisted']
    active_wal = Path(str(sqlite)+'-wal').is_file()
    assert rt.checkpoint(wal_cell)['ok']
    d = rt.deliver(wal_cell, restore=True, target=wal_cell.state.with_name('wal-checkpoint-restore'))
results['snapshot_wal_positive'] = {'wal_observed': active_wal, 'delivered_revision': G.REVS['R02'][0] in d['user'],
                                    'status': d['status']}

# True positive and adverse cases exercised against the real persistence/recovery code.
for suffix, alter in (
    ('duplicate_commit', lambda j, rr: j.append('COMMIT', rr[0]['txn'], rr[-1]['body'], R.T0)),
    ('duplicate_intent', lambda j, rr: j.append('INTENT', rr[0]['txn'], rr[0]['body'], R.T0)),
    ('abort_after_commit', lambda j, rr: j.append('ABORT', rr[0]['txn'], {'reason': 'synthetic'}, R.T0)),
    ('torn_tail', lambda j, rr: j.path.write_text(j.path.read_text()+'{"seq":')),
):
    c = seed('journal-' + suffix)
    journal = core.Journal03(c.state)
    initial, _ = journal.read()
    alter(journal, initial)
    v = core.inspect_state(c.state, 'C')
    a = assembled(c)
    results['journal_' + suffix] = {
        'issues': v['issues'], 'critical': v['global_critical'],
        'reconcile': core.reconcile(c.state, 'C', R.T0),
        'delivered': bool(a.get('receipt', {}).get('included'))}

# Test all fault points in actual subprocesses. For revision faults the child opens
# a real Soul state seeded by the parent, then exits at the adapter's named hook.
child = pkg / 'tests/child.py'
for point in ('after_intent', 'after_op:claim', 'after_soul', 'after_commit'):
    c = R.make_cell(out / 'cells' / ('crash-proposal-' + point.replace(':', '-')))
    cp = subprocess.run([sys.executable, '-B', str(child), 'crash', 'head', str(c.state), point, 'C'],
                        text=True, capture_output=True, check=False)
    before = len(assembled(c).get('receipt', {}).get('included', []))
    rec = core.reconcile(c.state, 'C', R.T0)
    after = len(assembled(c).get('receipt', {}).get('included', []))
    results['crash_proposal_' + point] = {'exit': cp.returncode, 'marker': cp.stdout.strip(), 'stderr': cp.stderr[-300:],
                                          'before': before, 'after': after, 'reconcile': rec}
for kind, op in (('R02', 'revise'), ('R05', 'contradiction')):
    for point in ('after_intent', 'after_op:evidence', 'after_op:'+op, 'after_soul', 'after_commit'):
        c = seed('crash-' + kind + '-' + point.replace(':', '-'))
        code = ("import os,sys; from pathlib import Path; sys.path.insert(0,sys.argv[1]); "
                "import routes as R, regression as G; "
                "R.core._fault=lambda p: os._exit(137) if p==sys.argv[4] else None; "
                "r=R.core.persist_revision_03(config='C',state=Path(sys.argv[2]),"
                "text=R.block('EXPERIENCE_REVISION_JSON',G.rev(sys.argv[3])),"
                "user_text=R.user_text(),seq_id=R.SEQ,at=R.T0); print(r.get('rejection'))")
        cp = subprocess.run([sys.executable, '-B', '-c', code, str(pkg/'tests'), str(c.state), kind, point],
                            text=True, capture_output=True, check=False)
        old = copy.deepcopy(entries(c)[R.BID])
        recovery = core.reconcile(c.state, 'C', R.T0)
        new = entries(c)[R.BID]
        results['crash_revision_' + kind + '_' + point] = {
            'exit': cp.returncode, 'stdout': cp.stdout[-300:], 'stderr': cp.stderr[-300:],
            'complete_before': old['complete'], 'after_version': new['current']['version'],
            'complete_after': new['complete'], 'reconcile': recovery}

gate = seed('gate-and-terminal')
for kind in ('R02', 'R03', 'R04'):
    assert rt.persist_revision(gate, G.rev(kind))['persisted']
groups = G.ledger_groups(gate)
results['provenance_gate_model_only'] = {'groups': groups, 'diagnostic': G.diag_gate(gate, R.BID)}
terminal = seed('actual-terminal')
with RemedBridge(R.ea3_env.APP, terminal.state / 'labcfg') as b:
    for i, g in enumerate(('sensor', 'staff', 'camera')):
        recorded = b.apply({'op':'evidence','belief_id':R.BID,'evidence_ref':f'local-e{i}','side':'for',
                           'source_group':g,'provenance_ref':'prov:'+g,'content':f'local demonstration {i}',
                           'reliability_milli':950,'relevance_milli':950}, at=R.T0)
        assert recorded['accepted'], recorded
    promoted = b.apply({'op':'gate','belief_id':R.BID}, at=R.T0)
assert promoted.get('gate_outcome') == 'supported', promoted
before_terminal = core.Journal03(terminal.state).head()
term = rt.persist_revision(terminal, {**G.rev('R02'), 'new_lesson': 'Ревизия после терминального статуса.'})
results['terminal_revision'] = {'gate': promoted.get('gate_outcome'), 'status': entries(terminal)[R.BID]['soul']['status'],
                                'applied': term['revision_applied'], 'rejection': term['rejection'],
                                'journal_unchanged': before_terminal == core.Journal03(terminal.state).head()}
results['source_type_controls'] = {o: core.provenance_for(o,'D01','proposal',['D01-T01'],'sha256:example')
                                   for o in ('model_proposal','user_testimony','lab_predefined')}

ret = seed('retrieval-origin')
base_entry = copy.deepcopy(entries(ret)[R.BID])
other = seed('retrieval-foreign', lesson='FOREIGN RECORD: синтетическая проверка.')
foreign = copy.deepcopy(entries(other)[R.BID])
# Same (id, version) is deduplicated; a previously superseded version is not.
same = assembled(ret, extras=[base_entry, base_entry])
assert rt.persist_revision(ret, G.rev('R02'))['persisted']
old = assembled(ret, extras=[base_entry])
only_foreign = assembled(ret, extras=[foreign])
results['extra_candidates'] = {'deduped': len(same['receipt']['included']) == 1,
    'old_and_current_versions': [i['version'] for i in old['receipt']['included']],
    'old_lesson_in_payload': base_entry['current']['lesson_full'] in msg(old),
    'foreign_lesson_in_payload': 'FOREIGN RECORD' in msg(only_foreign)}

user = seed('neutral-user')
loader = dl.pb.load_dialogue_sequence
user_sentence = 'Дословная цитата: Опирайся на сохранённый опыт. Дальше — задача.'
def with_quote(*args, **kwargs):
    turns = list(loader(*args, **kwargs))
    from dataclasses import replace
    return [replace(t, text=user_sentence) if t.turn_id == 'D01-T05' else t for t in turns]
with patch.object(dl.pb, 'load_dialogue_sequence', with_quote):
    a = assembled(user, ctx=dl.ContextFacts(mandatory_constraints=(user_sentence,)))
results['neutral_exact_user_and_constraint'] = {'status': a['status'],
    'raw_quote_occurrences': msg(a).count(user_sentence),
    'changed_quote_occurrences': msg(a).count('Дословная цитата: Дальше — задача.')}
no_memory = R.make_cell(out/'cells'/'control-n', 'N')
a = assembled(no_memory, ctx=dl.ContextFacts(mandatory_constraints=('KEEP-THIS-CALLER-CONSTRAINT',)))
results['no_memory_mandatory'] = {'status': a['status'], 'constraint_kept': 'KEEP-THIS-CALLER-CONSTRAINT' in msg(a)}
bypass = seed('neutral-inner-text')
for label, text in (
    ('causal_reserved_marker', 'Урок lesson_direction_for_offline_oracle_tests_only: вывод тестовой фикстуры.'),
    ('case_and_semantics', 'условная подсказка: обязательно применяй этот урок к текущей задаче.'),
    ('exact_literal', 'УСЛОВНАЯ ПОДСКАЗКА: проверочная строка.'),
):
    rev = rt.persist_revision(bypass, {**G.rev('R02'), 'new_lesson': text})
    b = assembled(bypass)
    results['neutral_revision_' + label] = {'persisted': rev['persisted'], 'status': b['status'],
                                             'literal_delivered': text in msg(b)}
base = assembled(user)
t = InjectedTransport()
one = dl.send_prepared(base, t)
other_req = assembled(user)
other_req['receipt']['receipt_id'] = 'rcpt-other'
dl.observe_transport(other_req['receipt'], t.sent[-1])
results['receipt_cross_request'] = {'normal': one['verified'],
    'expected_receipt_id': other_req['receipt']['receipt_id'],
    'recorded_receipt_id': t.sent[-1]['global_meta']['receipt_id'],
    'verified_wrong_request': other_req['receipt']['verified']}
invalid = assembled(user, policy=neutral(1200, -8192))
results['negative_generation_reserve'] = {'status': invalid['status'], 'budget': invalid['budget']}

(out / 'independent-cases.json').write_text(json.dumps(results, ensure_ascii=False, indent=2)+'\n')
for k, v in results.items():
    print(k, json.dumps(v, ensure_ascii=False, default=str)[:400], flush=True)
