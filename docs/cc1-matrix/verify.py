"""Offline archive audit. No network calls or credentials.

This is NOT an attestation of model compatibility. It checks processed-archive
integrity and consistency, exposes author-recorded judgments as self-reported,
and performs bounded mechanical probes. Raw HTTP receipts and complete
natural-language grading are absent; http_status, finish_reason, token counts,
upstream identity and author fact-check labels are not independently verified.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
VENDORS = 'deepseek zhipu openai google anthropic moonshot minimax'.split()
TASKS = ['M1', 'M2', 'M3', 'M4']
HEX_ID = re.compile(r'\b[0-9a-f]{16}\b')


def require(ok, detail):
    if not ok:
        raise ValueError(detail)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def report_sections(messages):
    """Parse the literal JSON blocks embedded in the frozen user prompt."""
    user = '\n'.join(m['content'] for m in messages if m['role'] == 'user')
    parts = {}
    markers = [('summary', '【体检汇总】', '{'), ('findings', '【问题明细】', '['),
               ('rules', '【规则目录简表】', '[')]
    for label, marker, start_char in markers:
        begin = user.index(marker) + len(marker)
        text = user[begin:]
        offset = text.index(start_char)
        parts[label], _ = json.JSONDecoder().raw_decode(text[offset:])
    return parts


def derive_static_expectations(sections):
    """Recompute task facts from the literal report, not from boolean labels."""
    findings, summary, rules = (sections[k] for k in ('findings', 'summary', 'rules'))
    enabled = {r['id'] for r in rules if r['enabled']}
    errors = sum(f['severity'] == 'error' for f in findings)
    warnings = sum(f['severity'] == 'warning' for f in findings)
    require(summary['total_findings'] == len(findings), 'input summary total != literal findings')
    require((summary['error'], summary['warning']) == (errors, warnings), 'input summary counts != literal findings')
    require(summary['passed'] is (errors == 0), 'input summary passed != literal error count')
    used_rules = {f['rule_id'] for f in findings}
    require(used_rules <= enabled, 'input contains finding from disabled/unknown rule')
    designators = sorted({f['location']['designator'] for f in findings if f['location']['designator'] is not None})
    return dict(static_exit=int(errors > 0), error=errors, warning=warnings,
                rule_ids=sorted(used_rules), designators=designators)


def main():
    parser = argparse.ArgumentParser(description='Audit the processed CC1 diagnostic archive; not a model certification.')
    parser.add_argument('--source', type=Path)
    parser.add_argument('--request', nargs=2, metavar=('VENDOR', 'TASK'))
    parser.add_argument('--out', type=Path)
    args = parser.parse_args()
    if bool(args.request) != bool(args.out):
        parser.error('use --request VENDOR TASK with --out PATH')
    paths = {f'inputs/{t}.json' for t in TASKS}
    paths.update(f'answers/{v}/{t}.json' for v in VENDORS for t in TASKS)
    files = {}
    for line in (ROOT/'SHA256SUMS.txt').read_text(encoding='utf8').splitlines():
        expected, name = line.split('  ', 1)
        require(name in paths and name not in files, name)
        raw = (ROOT/name).read_bytes().replace(b'\r\n', b'\n')
        require(digest(raw) == expected, name)
        files[name] = json.loads(raw)
    require(files.keys() == paths, 'missing records')
    reported_passes = {v: 0 for v in VENDORS}
    payloads = {}
    mechanical_conflicts = []
    for t in TASKS:
        case = files[f'inputs/{t}.json']
        prompt = json.dumps(case['messages'], ensure_ascii=False, sort_keys=True, separators=(',', ':'))
        require(case['task_id'] == t and digest(prompt.encode()) == case['prompt_sha256'], t)
        derived = derive_static_expectations(report_sections(case['messages']))
        exp = case['expected_result']
        require(derived == {k: exp[k] for k in derived}, t+' embedded report != expected_result')
        if args.source:
            repo = args.source.resolve()
            env = dict(os.environ, PYTHONPATH=str(repo/'src'), PYTHONUTF8='1')
            proc = subprocess.run([sys.executable, '-B', '-m', 'eprj3_doctor.cli', 'check',
                                   'tests/fixtures/'+case['fixture']+'/project', '--format', 'json'],
                                  env=env, cwd=repo, capture_output=True, timeout=60)
            report = json.loads(proc.stdout)
            require(proc.returncode == exp['static_exit'], t+' exit')
            require(all(report['summary'][k] == exp[k] for k in ('error', 'warning')), t+' counts')
            require({x['rule_id'] for x in report['findings']} == set(exp['rule_ids']), t+' rules')
            print(t, 'fresh static core OK; input literal report and expected_result consistent')
        else:
            print(t, 'literal embedded report/expected_result consistent; fresh static recomputation NOT RUN (no --source)')
        prompt_ids = set(HEX_ID.findall(prompt))
        for v in VENDORS:
            a = files[f'answers/{v}/{t}.json']
            require((a['vendor_id'], a['task_id'], a['prompt_sha256']) == (v, t, case['prompt_sha256']), v+t)
            # These are recorded labels, not independently observed HTTP receipts.
            require(a['http_status'] == 200 and a['finish_reason'] == 'stop' and a['content'].strip(), v+t)
            require(digest(a['content'].encode()) == a['content_sha256'], v+t)
            flags = [a['static_check_pass'], a['ai_call_pass'], a['fact_check_pass']]
            require(all(type(flag) is bool for flag in flags), v+t+' judgment flags must be bool')
            declared_ok = all(flags) and a['requested_model'] == a['response_model']
            require(a['overall_status'] == ('PASS' if declared_ok else 'FAIL'), v+t+' overall vs recorded flags')
            # Bounded objective probe: report object IDs are 16 lowercase hex digits.
            # New IDs not present in the prompt are candidate identifier inventions;
            # matching a report ID does not prove the surrounding prose is correct.
            invented = sorted(set(HEX_ID.findall(a['content'])) - prompt_ids)
            if invented:
                require(not a['fact_check_pass'] and not declared_ok and a['overall_status'] == 'FAIL',
                        v+t+' invented identifier conflicts with recorded PASS')
                mechanical_conflicts.append((v, t, invented))
            reported_passes[v] += int(declared_ok)
            payloads[v, t] = dict(a['request_parameters'], model=a['requested_model'], messages=case['messages'])
    print('Recorded author-declared passes (SELF-REPORTED, NOT independently verified):', reported_passes)
    print('Recorded complete vendors (self-reported):', sum(n == 4 for n in reported_passes.values()), 'of', len(VENDORS))
    if mechanical_conflicts:
        for v, t, ids in mechanical_conflicts:
            print(f'Mechanical identifier probe: {v}/{t} contains report-like ID(s) absent from input: {", ".join(ids)}; archived FAIL label is consistent with this observable mismatch')
    print('Archive audit scope: hashes + literal prompt/expected facts + recorded-label consistency + bounded ID probe only.')
    print('NOT independently verified: raw HTTP receipts, timestamps, token usage, channel/upstream identity, general natural-language correctness, or compatibility with any later version.')
    if args.request:
        key = tuple(args.request)
        require(key in payloads, 'unknown vendor or task')
        with args.out.open('x', encoding='utf8') as out:
            json.dump(payloads[key], out, ensure_ascii=False, indent=2)


if __name__ == '__main__':
    main()
