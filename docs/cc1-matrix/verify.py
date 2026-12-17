"""Offline archive check. No network calls or credentials."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
VENDORS = 'deepseek zhipu openai google anthropic moonshot minimax'.split()
TASKS = ['M1', 'M2', 'M3', 'M4']

def require(ok, detail):
    if not ok:
        raise ValueError(detail)

def digest(data):
    return hashlib.sha256(data).hexdigest()

def main():
    parser = argparse.ArgumentParser()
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
    passed = {v: 0 for v in VENDORS}
    payloads = {}
    for t in TASKS:
        case = files[f'inputs/{t}.json']
        prompt = json.dumps(case['messages'], ensure_ascii=False, sort_keys=True, separators=(',', ':'))
        require(case['task_id'] == t and digest(prompt.encode()) == case['prompt_sha256'], t)
        if args.source:
            repo = args.source.resolve()
            env = dict(os.environ, PYTHONPATH=str(repo/'src'), PYTHONUTF8='1')
            proc = subprocess.run([sys.executable, '-B', '-m', 'eprj3_doctor.cli', 'check',
                                   'tests/fixtures/'+case['fixture']+'/project', '--format', 'json'],
                                  env=env, cwd=repo, capture_output=True, timeout=60)
            report = json.loads(proc.stdout)
            exp = case['expected_result']
            require(proc.returncode == exp['static_exit'], t+' exit')
            require(all(report['summary'][k] == exp[k] for k in ('error', 'warning')), t+' counts')
            require({x['rule_id'] for x in report['findings']} == set(exp['rule_ids']), t+' rules')
            print(t, 'static OK')
        for v in VENDORS:
            a = files[f'answers/{v}/{t}.json']
            require((a['vendor_id'], a['task_id'], a['prompt_sha256']) == (v, t, case['prompt_sha256']), v+t)
            require(a['http_status'] == 200 and a['finish_reason'] == 'stop' and a['content'].strip(), v+t)
            require(digest(a['content'].encode()) == a['content_sha256'], v+t)
            ok = a['static_check_pass'] and a['ai_call_pass'] and a['fact_check_pass'] and a['requested_model'] == a['response_model']
            require(a['overall_status'] == ('PASS' if ok else 'FAIL'), v+t)
            passed[v] += int(ok)
            payloads[v,t] = dict(a['request_parameters'], model=a['requested_model'], messages=case['messages'])
    print('Recorded task passes:', passed, 'Complete vendors:', sum(n == 4 for n in passed.values()))
    if args.request:
        key = tuple(args.request)
        require(key in payloads, 'unknown vendor or task')
        with args.out.open('x', encoding='utf8') as out:
            json.dump(payloads[key], out, ensure_ascii=False, indent=2)

if __name__ == '__main__':
    main()
