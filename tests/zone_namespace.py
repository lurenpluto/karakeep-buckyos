#!/usr/bin/env python3
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import time

if os.getpid() != 1 or len(next(line.split()[1:] for line in Path('/proc/self/status').read_text().splitlines() if line.startswith('NSpid:'))) < 2:
    raise RuntimeError('Run only through unshare --mount --net --pid --fork --uts; refusing host execution')
base = Path(sys.argv[1]).resolve()
outer_pid = next(line.split()[1] for line in Path('/proc/self/status').read_text().splitlines() if line.startswith('NSpid:'))
(base / 'namespace.pid').write_text(outer_pid)


def run(*args):
    subprocess.run(args, check=True)


run('mount', '--make-rprivate', '/')
run('mount', '-t', 'proc', 'proc', '/proc')
run('mount', '-t', 'tmpfs', 'tmpfs', '/opt')
Path('/opt/buckyos').mkdir()
run('mount', '--bind', str(base / 'root'), '/opt/buckyos')
run('mount', '-t', 'tmpfs', 'tmpfs', '/mnt')
Path('/mnt/lab').mkdir()
run('mount', '--bind', str(base / 'work'), '/mnt/lab')
run('mount', '-t', 'tmpfs', '-o', 'mode=1777', 'tmpfs', '/tmp')
run('mount', '-t', 'tmpfs', 'tmpfs', '/run')
run('mount', '--bind', '/mnt/lab/hosts', '/etc/hosts')
run('hostname', 'karakeep-pikg-lab')
run('ip', 'link', 'set', 'lo', 'up')
run('ip', 'link', 'add', 'ood0', 'type', 'dummy')
run('ip', 'addr', 'add', '192.0.2.1/24', 'dev', 'ood0')
run('ip', 'link', 'set', 'ood0', 'up')
os.environ.update(BUCKYOS_ROOT='/opt/buckyos', HOME='/mnt/lab/home')
Path('/mnt/lab/home').mkdir(exist_ok=True)
docker_log = open('/mnt/lab/docker.log', 'ab', buffering=0)
Path('/mnt/lab/docker-daemon.json').write_text('{}\n')
docker = subprocess.Popen(['dockerd', '--config-file', '/mnt/lab/docker-daemon.json', '--data-root', str(base / 'docker'), '--exec-root', '/run/kk-docker',
    '--pidfile', '/run/kk-docker.pid', '--host', 'unix:///run/docker.sock',
    '--exec-opt', 'native.cgroupdriver=cgroupfs'], stdout=docker_log, stderr=docker_log)
Path('/mnt/lab/namespace-ready.json').write_text(json.dumps({'network': os.readlink('/proc/self/ns/net'),
    'pid': os.readlink('/proc/self/ns/pid'), 'root': '/opt/buckyos', 'shared_docker_socket': False}))
running = True
node = None


def finish(*_):
    global running
    running = False


signal.signal(signal.SIGTERM, finish)
signal.signal(signal.SIGINT, finish)
while running:
    if Path('/mnt/lab/start-node').exists() and node is None:
        Path('/mnt/lab/start-node').unlink()
        node_log = open('/mnt/lab/node.log', 'ab', buffering=0)
        node = subprocess.Popen(['/opt/buckyos/bin/node-daemon/node_daemon'], cwd='/opt/buckyos',
                                stdout=node_log, stderr=node_log)
    time.sleep(0.5)
for child in [node, docker]:
    if child and child.poll() is None:
        child.terminate()
        try:
            child.wait(timeout=20)
        except subprocess.TimeoutExpired:
            child.kill()
            child.wait()
