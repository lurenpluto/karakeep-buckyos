#!/usr/bin/env python3
import argparse
from contextlib import contextmanager
import fcntl
import hashlib
import json
import os
from pathlib import Path
import secrets
import shutil
import subprocess
import tempfile
import time

from lab import ROOT, LOCAL, docker

IMAGE = 'local/buckyos-karakeep-lite:0.1.0-amd64'
PORTS = {'lite': 18482, 'lite-restore': 18483}


def private_json(path, value):
    fd, name = tempfile.mkstemp(prefix=path.name + '.', dir=path.parent)
    tmp = Path(name)
    try:
        with os.fdopen(fd, 'w') as stream:
            json.dump(value, stream, indent=2)
            stream.write('\n')
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


@contextmanager
def locked():
    LOCAL.mkdir(mode=0o700, exist_ok=True)
    path = LOCAL / 'lite-operation.lock'
    fd = os.open(path, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, 'a') as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise RuntimeError('Another Lite lifecycle operation is active') from None
        yield


def compose(instance, *args, capture=False):
    return docker('compose', '--project-name', 'kk-lab-' + instance, '--env-file',
                  str(LOCAL / instance / 'compose.env'), '-f', str(ROOT / 'compose.lite.yaml'),
                  '--profile', 'public', *args, capture=capture)


def config_path(instance):
    return LOCAL / instance / 'data/.buckyos/instance.json'


def config(instance):
    return json.loads(config_path(instance).read_text())


def write_env(instance, bootstrap=False):
    values = {'LITE_IMAGE': IMAGE, 'PROJECT_DIR': str(ROOT), 'INSTANCE_DIR': str(LOCAL / instance),
              'WEB_PORT': str(PORTS[instance]), 'BOOTSTRAP': str(int(bootstrap))}
    target = LOCAL / instance / 'compose.env'
    target.write_text(''.join(f'{key}={value}\n' for key, value in values.items()))
    target.chmod(0o600)


def prepare():
    base = LOCAL / 'lite'
    if base.exists():
        raise RuntimeError('Lite directory exists; refusing to overwrite configuration or data')
    (base / 'data/.buckyos').mkdir(parents=True, mode=0o700)
    for directory in [base, base / 'data']:
        directory.chmod(0o700)
    private_json(config_path('lite'), {'version': 1, 'origin': 'http://127.0.0.1:18482',
                 'secret': secrets.token_hex(32), 'phase': 'bootstrap'})
    private_json(base / 'credentials.json', {'email': 'karakeep-lite@example.invalid',
                 'name': 'Karakeep Lite Lab', 'password': secrets.token_urlsafe(24)})
    write_env('lite', True)
    print('Prepared independent private Lite configuration; no credentials printed')


def web_id(instance):
    ids = compose(instance, 'ps', '-a', '-q', 'web', capture=True).split()
    if len(ids) != 1:
        raise RuntimeError('Expected exactly one Lite web container')
    return ids[0]


def wait_ready(instance):
    cid = web_id(instance)
    for _ in range(60):
        try:
            docker('exec', cid, 'node', '-e',
                   "fetch('http://127.0.0.1:3000/api/health').then(r=>process.exit(r.ok?0:1)).catch(()=>process.exit(1))",
                   capture=True)
            return
        except RuntimeError:
            time.sleep(2)
    raise RuntimeError('Lite web did not become reachable; business readiness is not confirmed')


def private_api(instance, action):
    data = {'credentials': json.loads((LOCAL / instance / 'credentials.json').read_text()),
            'origin': config(instance)['origin'], 'action': action}
    script = (ROOT / 'scripts/initialize-api.mjs').read_text()
    cmd = ['docker', 'exec', '-i', web_id(instance), 'node', '--input-type=module', '-e', script]
    result = subprocess.run(cmd, input=json.dumps(data), text=True, capture_output=True)
    if result.returncode and 'permission denied' in result.stderr.lower():
        result = subprocess.run(['sudo', '-n', *cmd], input=json.dumps(data), text=True, capture_output=True)
    if result.returncode:
        raise RuntimeError('Private account verification failed; no public entrance opened: ' + result.stderr[:300])
    return json.loads(result.stdout)


def initialize(pause_after_account=False):
    instance = 'lite'
    state = config(instance)
    compose(instance, 'stop', 'edge')
    write_env(instance, state['phase'] == 'bootstrap')
    compose(instance, 'up', '-d', 'web', 'fixture')
    info = json.loads(docker('inspect', web_id(instance), capture=True))[0]
    if info['HostConfig'].get('PortBindings'):
        raise RuntimeError('Initialization requires a web container with no published ports')
    networks = info['NetworkSettings']['Networks']
    for name in networks:
        if not json.loads(docker('network', 'inspect', name, capture=True))[0]['Internal']:
            raise RuntimeError('Initialization requires an internal network')
    wait_ready(instance)
    if state['phase'] == 'bootstrap':
        receipt = private_api(instance, 'initialize')
        private_json(LOCAL / instance / 'initial-account.json', receipt)
        if pause_after_account:
            print('Paused after private account creation; no entrance opened; rerun initialize to resume')
            return
        state['phase'] = 'closing'
        private_json(config_path(instance), state)
        write_env(instance, False)
        compose(instance, 'up', '-d', '--force-recreate', 'web')
        wait_ready(instance)
    receipt = private_api(instance, 'verify-closed')
    state['phase'] = 'ready'
    private_json(config_path(instance), state)
    private_json(LOCAL / instance / 'initialization.json', receipt)
    compose(instance, 'up', '-d', 'edge')
    print(json.dumps({'phase': 'ready', **receipt, 'port': PORTS[instance]}))


def up(instance):
    if config(instance)['phase'] != 'ready':
        raise RuntimeError('Initialization is not complete; use initialize first')
    compose(instance, 'up', '-d', 'web', 'fixture')
    wait_ready(instance)
    private_api(instance, 'verify-closed')
    compose(instance, 'up', '-d', 'edge')


def backup():
    instance = 'lite'
    if config(instance)['phase'] != 'ready':
        raise RuntimeError('Only a fully initialized instance can be backed up')
    info = json.loads(docker('inspect', web_id(instance), capture=True))[0]
    if not info['State']['Running']:
        raise RuntimeError('Backup expects the running Lite experiment; refusing to change its initial state')
    stamp = time.strftime('%Y%m%dT%H%M%S', time.gmtime())
    dst = LOCAL / 'lite-backups' / stamp
    dst.mkdir(parents=True, mode=0o700)
    succeeded = False
    try:
        compose(instance, 'stop', '-t', '30', 'edge', 'web')
        info = json.loads(docker('inspect', web_id(instance), capture=True))[0]
        if info['State']['Status'] != 'exited':
            raise RuntimeError('Web/workers still running; refusing inconsistent backup')
        subprocess.run(['sudo', '-n', 'tar', '--numeric-owner', '-cpf', str(dst / 'data.tar'),
                        '-C', str(LOCAL / instance), 'data'], check=True)
        subprocess.run(['sudo', '-n', 'chown', f'{os.getuid()}:{os.getgid()}', str(dst / 'data.tar')], check=True)
        (dst / 'data.tar').chmod(0o600)
        for name in ['credentials.json', 'objects.json']:
            shutil.copy2(LOCAL / instance / name, dst / name)
        digest = hashlib.sha256((dst / 'data.tar').read_bytes()).hexdigest()
        manifest = {'version': 1, 'image': IMAGE, 'sha256': digest, 'bytes': (dst / 'data.tar').stat().st_size,
                    'writers_stopped': True, 'scope': ['SQLite', 'queue', 'assets', 'instance-secret-and-origin']}
        private_json(dst / 'manifest.json', manifest)
        (LOCAL / 'lite-last-backup').write_text(str(dst))
        succeeded = True
    finally:
        if not succeeded:
            (dst / 'manifest.json').unlink(missing_ok=True)
        up(instance)
    print(json.dumps(manifest))


def restore():
    source = Path((LOCAL / 'lite-last-backup').read_text().strip())
    manifest = json.loads((source / 'manifest.json').read_text())
    if hashlib.sha256((source / 'data.tar').read_bytes()).hexdigest() != manifest['sha256']:
        raise RuntimeError('Backup digest mismatch')
    dst = LOCAL / 'lite-restore'
    dst.mkdir(mode=0o700)
    subprocess.run(['sudo', '-n', 'tar', '--numeric-owner', '-xpf', str(source / 'data.tar'), '-C', str(dst)], check=True)
    for name in ['credentials.json', 'objects.json']:
        shutil.copy2(source / name, dst / name)
    state = config('lite-restore')
    state.update(origin='http://127.0.0.1:18483', phase='ready')
    private_json(config_path('lite-restore'), state)
    write_env('lite-restore')
    up('lite-restore')
    print('Independent restore is running; fresh-session business verification is required')


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser()
    parser.add_argument('action', choices=['build', 'prepare', 'initialize', 'up', 'stop', 'restart', 'backup', 'restore', 'status'])
    parser.add_argument('--instance', choices=PORTS, default='lite')
    parser.add_argument('--pause-after-account', action='store_true', help='Local interruption regression; leaves private bootstrap running')
    args = parser.parse_args()
    if args.instance != 'lite' and args.action not in ['up', 'stop', 'restart', 'status']:
        parser.error('This operation only targets lite; omit --instance')
    if args.pause_after_account and args.action != 'initialize':
        parser.error('--pause-after-account requires initialize')
    with locked():
        if args.action == 'build': docker('build', '-t', IMAGE, '-f', str(ROOT / 'container/Dockerfile'), str(ROOT))
        elif args.action == 'prepare': prepare()
        elif args.action == 'initialize': initialize(args.pause_after_account)
        elif args.action == 'backup': backup()
        elif args.action == 'restore': restore()
        elif args.action == 'up': up(args.instance)
        elif args.action == 'restart':
            compose(args.instance, 'stop', '-t', '30', 'web', 'edge')
            up(args.instance)
        elif args.action == 'stop': compose(args.instance, 'stop', '-t', '30')
        else: compose(args.instance, 'ps', '-a')


if __name__ == '__main__':
    main()
