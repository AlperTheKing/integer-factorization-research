"""Verify that the audited 2LP policy feeds genuine cycles to successful dependencies."""
import csv
import json
import os
from pathlib import Path
import subprocess

from native_build import HERE, MODES, MOUNTS, sha

PARAMETERS = ('bits cap allowed_lp q fb_size half_interval pmax lp_limit residual_limit '
              'sieve_hit nominal_hit bids smooth single double double_above_2P '
              'cycles_using_double useful_using_double dependencies useful full success').split()
RUNNER = Path('/private/tmp/qs-norm-runner/runner')
A4 = Path('/private/tmp/pairproof-a4-01/liba4pair.dylib')


def checked_case(label, name, cap):
    env = dict(os.environ, PAIRPROOF_REFERENCES=str(MOUNTS / name), A4PAIR_LIB=str(A4))
    cmd = [str(RUNNER), f'retained{cap}']
    result = subprocess.run(cmd, env=env, text=True, input=label['n_hex']+'\n',
                            capture_output=True, timeout=60)
    if result.returncode:
        raise RuntimeError((name, label, result.stderr, result.stdout))
    tool, n, p, q, _, _, p_status, q_status, _, _ = result.stdout.strip().split()
    assert tool == cmd[1] and (n, p, q) == tuple(label[k+'_hex'] for k in 'npq')
    assert int(p,16)*int(q,16) == int(n,16) and p_status in ('1','2') and q_status in ('1','2')
    record = dict(mount=name, n_hex=n, p_hex=p, q_hex=q, cap=cap, bits=int(label['bits']),
                  a4_p=int(p_status), a4_q=int(q_status))
    if not name.startswith('qa_'):
        assert not result.stderr, result.stderr
        return record
    traces = [s.split()[1:] for s in result.stderr.splitlines() if s.startswith('TWOLP ')]
    assert len(traces) == 1 and len(traces[0]) == len(PARAMETERS), (result.stderr, traces)
    audit = {k: (float(v) if k in ('sieve_hit','nominal_hit') else int(v))
             for k, v in zip(PARAMETERS, traces[0])}
    assert audit['bits'] == record['bits'] and audit['cap'] == cap
    assert audit['sieve_hit'] == max(audit['nominal_hit'], 2*audit['residual_limit'])
    assert audit['bids'] == 1 and audit['success'] == 1 and audit['useful'] >= 1
    mode = name.removeprefix('qa_')
    if mode == 'one':
        assert audit['allowed_lp'] == 1 and audit['residual_limit'] == audit['lp_limit']
        assert audit['double'] == audit['cycles_using_double'] == 0
    else:
        assert audit['allowed_lp'] == 2 and audit['residual_limit'] == audit['pmax'] * audit['lp_limit']
        assert audit['double'] > 0 and audit['cycles_using_double'] > 0
        if mode == 'two_small':
            assert audit['double_above_2P'] == 0
    return dict(**record, audit=audit)


def main():
    digests = {}
    for name in ('native-build.json','native-debug-build.json'):
        builds = json.loads((HERE / name).read_text())['builds']
        for mount, spec in builds.items():
            actual = sha(MOUNTS / mount / 'retained.dylib')
            assert actual == spec['dso']
            digests[mount] = actual
    with (HERE.parent / 'sieve_norm' / 'inputs.tsv').open() as fp:
        labels = list(csv.DictReader(fp, delimiter='\t'))
    rows = []
    for bits in (144,168,192):
        label = next(r for r in labels if r['bits'] == str(bits) and r['group'] == 'balanced')
        for cap in (1,2):
            diagnostics = []
            for mode in MODES:
                for mount in (mode, 'qa_'+mode):
                    result = checked_case(label,mount,cap)
                    rows.append(result)
                    if 'audit' in result:
                        diagnostics.append(result['audit'])
            for key in ('q', 'fb_size', 'half_interval', 'pmax', 'lp_limit', 'nominal_hit', 'bids'):
                assert len({r[key] for r in diagnostics}) == 1, (key, diagnostics)
            print(bits, cap, [(r['double'],r['cycles_using_double'],r['useful_using_double'])
                              for r in diagnostics], flush=True)
    assert all(r['audit']['useful_using_double'] >= 1 for r in rows if r['mount'] in ('qa_two','qa_two_small'))
    assert any(r['audit']['double_above_2P'] > 0 for r in rows if r['mount']=='qa_two')
    outcome = dict(runner=sha(RUNNER), a4=sha(A4), dsos=digests, rows=rows)
    (HERE / 'native-check.json').write_text(json.dumps(outcome, indent=2)+'\n')


if __name__ == '__main__':
    main()
