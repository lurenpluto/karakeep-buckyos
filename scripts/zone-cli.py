#!/usr/bin/env python3
import json
from pathlib import Path
import subprocess
import sys
import time

BASE = Path(__file__).resolve().parents[1] / '.local/pikg-zone'
pid = (BASE / 'namespace.pid').read_text().strip()
ns = ['sudo', '-n', 'nsenter', '-t', pid, '-m', '-n', '-p', '-u', '--',
      'env', 'BUCKYOS_ROOT=/opt/buckyos', 'HOME=/mnt/lab/home']
expected = json.loads((BASE / 'work/namespace-ready.json').read_text())['network']
observed = subprocess.run(['sudo', '-n', 'readlink', f'/proc/{pid}/ns/net'], capture_output=True, text=True, check=True).stdout.strip()
if observed != expected:
    raise RuntimeError('Namespace identity changed; refusing to use a stale PID')
label, *args = sys.argv[1:]
if not label.replace('-', '').isalnum():
    raise RuntimeError('Use an alphanumeric receipt label')
if (BASE / 'work' / (label + '.json')).exists():
    raise RuntimeError('Receipt already exists; use a new label and read the previous result before retrying')
deno = '/opt/buckyos/libexec/buckyos-tool/runtime/deno'
auth = subprocess.run(ns + [deno, 'run', '-A', '/mnt/lab/login.mjs'], capture_output=True, text=True)
if auth.returncode:
    (BASE / 'work' / (label + '-auth.log')).write_text(auth.stdout + auth.stderr)
    raise RuntimeError('Local owner login failed; inspect private receipt')
cmd = ['/opt/buckyos/bin/buckyos', '--non-interactive', '--yes', '--zone', 'karakeep-lite.test',
       '--endpoint', 'http://127.0.0.1:3180', '--session-token-file', '/mnt/lab/owner-token', '--timeout', '5m', *args]
start = time.monotonic()
result = subprocess.run(ns + ['sh', '-c', 'cd /mnt/lab; exec "$@"', 'sh', *cmd], capture_output=True, text=True)
(BASE / 'work' / (label + '.json')).write_text(result.stdout)
(BASE / 'work' / (label + '.stderr')).write_text(result.stderr)
try:
    value = json.loads(result.stdout)
except ValueError:
    value = {'ok': False, 'error': 'non-JSON result; inspect private receipt'}
data = value.get('data', {})
print(json.dumps({'label': label, 'exit': result.returncode, 'seconds': round(time.monotonic()-start, 2),
    'ok': value.get('ok'), 'error': value.get('error'), 'data': {k: v for k, v in data.items()
    if k in ['task_id', 'action', 'state', 'phase', 'readiness', 'app_version', 'serving_version', 'ready_instance_count']}}))
sys.exit(result.returncode)
