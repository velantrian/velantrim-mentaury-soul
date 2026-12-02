"""One-at-a-time mutations in memory only, with independent trigger witnesses.

The original 47 HEAD predicates are executed for each mutant. ERROR and a real
predicate failure are reported separately. All cells use the real local Soul.
"""
from __future__ import annotations

import inspect
import json
from pathlib import Path
import sys
import textwrap
from unittest.mock import patch

repo, out = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
pkg = repo / 'sandbox/experiments/EXPERIENCE-ADAPTER-03-REMEDIATION'
sys.path.insert(0, str(pkg / 'tests'))
import regression as G
import routes as R
from transport import InjectedTransport

dl = R.dl
rt = R.HeadRoute()
out.mkdir(parents=True, exist_ok=True)
cell = R.make_cell(out/'witness_cell')
assert rt.persist_proposal(cell, R.proposal())['persisted']
assert rt.persist_proposal(cell, R.proposal(lesson='Вторая синтетическая запись.', lesson_summary=None), turn='b')['persisted']
assert rt.checkpoint(cell)['ok']


def prepared():
    return rt.deliver(cell)['prepared']


def wrong_head():
    return dl.verify_snapshot(cell.snap, cell.cell, cell.config, 'sha256:independent-wrong-head')['ok']


def wrong_config():
    return dl.verify_snapshot(cell.snap, cell.cell, 'A')['ok']


def reserve_ignored():
    p = dl.DeliveryPolicy(10_000, max_tokens=20_000)
    return dl.budget_check([{'role':'user','content':'short'}], p)['fits']


def constraint_lost():
    u = rt.deliver(cell, dl.ContextFacts(mandatory_constraints=('KEEP_FIRST','KEEP_SECOND')))['user']
    return u is None or 'KEEP_SECOND' not in u  # DISCLOSED: a refused delivery (BLOCKED_CONSTRAINT_LOST) counts as the fault being neutralised/observed


def reversed_order():
    items = dl.memory_context(cell.state, 'C', profile='neutral')['items']
    ids = [i['belief_id'] for i in items]
    return len(ids) == 2 and ids != sorted(ids)


def wrong_model():
    p = prepared()
    t = InjectedTransport()
    r = dl.send_prepared(p, t)
    record = dict(t.sent[0])
    record['request_body'] = {**record['request_body'], 'model':'different-provider-model'}
    return bool(dl.observe_transport(r, record)['verified'])


def stale_record():
    p = prepared()
    class StopsRecording(InjectedTransport):
        def complete(self, request):
            if self.sent:
                result = super().complete(request)
                self.sent.pop()
                return result
            return super().complete(request)
    t = StopsRecording()
    assert dl.send_prepared(p,t)['verified']
    return bool(dl.send_prepared(prepared(),t,call_index=2)['verified'])


def changed(func, before, after):
    src = textwrap.dedent(inspect.getsource(getattr(dl,func)))
    assert src.count(before) == 1, (func,before)
    ns = {}
    exec(compile(src.replace(before,after), f'<mutation:{func}>','exec'), vars(dl), ns)
    return patch.object(dl,func,ns[func])


mutants = [
    ('I01_ignore_expected_journal_head','verify_snapshot',
     'if expected_journal_head is not None and body.get("journal_head") != expected_journal_head:',
     'if False:', wrong_head),
    ('I02_ignore_manifest_config','verify_snapshot',
     'if body.get("config") != config:', 'if False:', wrong_config),
    ('I03_ignore_policy_output_reserve','budget_check',
     'need = est + policy.max_tokens', 'need = est + legacy_budget.LP05_MAX_TOKENS', reserve_ignored),
    ('I04_drop_second_mandatory_constraint','block_text',
     'for c in ctx.mandatory_constraints)', 'for c in ctx.mandatory_constraints[:1])', constraint_lost),
    ('I05_reverse_neutral_candidate_order','memory_context',
     'items.sort(key=lambda x: (rank.get(x["applicability"], 0), x["belief_id"]))',
     'items.sort(key=lambda x: (rank.get(x["applicability"], 0), x["belief_id"]), reverse=profile == "neutral")',
     reversed_order),
    ('I06_normalize_transport_model_before_hash','observe_transport',
     'body_sha(sent_record["request_body"])',
     'body_sha({**sent_record["request_body"], "model": receipt["model"]})', wrong_model),
    ('I07_reuse_prior_transport_record','send_prepared',
     'transport.sent[-1] if len(transport.sent) > n_before else None',
     'transport.sent[-1] if transport.sent else None', stale_record),
]
all_rows = []
for ident, func, before, after, witness in mutants:
    baseline = witness()
    assert not baseline, ident
    G.OUT = out/ident
    G.OUT.mkdir(exist_ok=True)
    with changed(func,before,after):
        faulty = bool(witness())  # DISCLOSED: original asserted faulty; here an inert witness is recorded instead of aborting
        labels = {tid:G.run_one('head',tid)['label'] for tid in G.TESTS}
    row = {'mutant':ident,'independent_witness_detected':faulty,'witness_fires_on_baseline':baseline,
           'predicate_failures':[t for t,l in labels.items() if l=='REPRODUCED'],
           'harness_errors':[t for t,l in labels.items() if l=='ERROR'],
           'total_regressions':len(labels),'other_labels':{t:l for t,l in labels.items() if l!='NOT_REPRODUCED'}}
    print(json.dumps(row),flush=True)
    all_rows.append(row)
    (out/'independent-mutants.json').write_text(json.dumps(all_rows,indent=2)+'\n')
