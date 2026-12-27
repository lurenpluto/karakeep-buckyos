#!/usr/bin/env python3
import argparse
import hashlib
import gzip
import json
import os
from pathlib import Path
import secrets
import shutil
import subprocess
import sys
import time
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
LOCAL = ROOT / ".local"
IMAGES = {
    "KARAKEEP_IMAGE": "ghcr.io/karakeep-app/karakeep:0.36.0",
    "CHROME_IMAGE": "ghcr.io/karakeep-app/karakeep-chrome:release",
    "MEILI_IMAGE": "getmeili/meilisearch:v1.55.0",
}
INSTANCES = {"main": 18480, "restore": 18481}

def image_locks():
    path = ROOT / "evidence/20261228-image-lock.json"
    return json.loads(path.read_text()) if path.exists() else {}

def pull():
    locks = image_locks()
    for key, tag in IMAGES.items():
        docker("pull", locks.get(key, {}).get("resolved", tag))

def docker(*args, capture=False):
    cmd = ["docker", *args]
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode and "permission denied" in p.stderr.lower():
        p = subprocess.run(["sudo", "-n", *cmd], capture_output=True, text=True)
    if p.returncode:
        raise RuntimeError(p.stderr.strip()[:1500])
    if capture:
        return p.stdout
    print(p.stdout, end="")
    print(p.stderr, end="", file=sys.stderr)

def write_json(p, obj):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n")
    p.chmod(0o600 if LOCAL in p.parents else 0o644)

def env_values(instance):
    out = {}
    for line in (LOCAL / f"{instance}.env").read_text().splitlines():
        k, v = line.split("=", 1)
        out[k] = v
    return out

def write_env(instance, values):
    p = LOCAL / f"{instance}.env"
    p.write_text("".join(f"{k}={v}\n" for k, v in values.items()))
    p.chmod(0o600)

def compose(instance, *args, capture=False):
    return docker("compose", "--project-name", "kk-lab-" + instance,
                  "--env-file", str(LOCAL / f"{instance}.env"), "-f",
                  str(ROOT / "compose.yaml"), *args, capture=capture)

def prepare():
    os.umask(0o077)
    LOCAL.mkdir(exist_ok=True, mode=0o700)
    if (LOCAL / "main.env").exists():
        raise RuntimeError("Existing lab configuration; use status, do not overwrite")
    locks = {}
    images = {}
    previous_locks = image_locks()
    for key, tag in IMAGES.items():
        d = json.loads(docker("image", "inspect", previous_locks.get(key, {}).get("resolved", tag), capture=True))[0]
        repo = tag.rsplit(":", 1)[0]
        digest = next(x for x in d["RepoDigests"] if x.startswith(repo + "@"))
        images[key] = digest
        locks[key] = {
            "requested": tag, "resolved": digest, "id": d["Id"],
            "architecture": d["Architecture"], "size_bytes": d["Size"],
            "version": next((x.split("=",1)[1] for x in d["Config"].get("Env",[])
                             if x.startswith("SERVER_VERSION=")), None),
            "revision": d["Config"].get("Labels",{}).get("org.opencontainers.image.revision"),
        }
    write_json(ROOT / "evidence/20261228-image-lock.json", locks)
    values = {**images, "PROJECT_DIR": str(ROOT), "INSTANCE_DIR": str(LOCAL / "main"),
              "WEB_PORT": str(INSTANCES["main"]), "NEXTAUTH_SECRET": secrets.token_hex(32),
              "MEILI_MASTER_KEY": secrets.token_hex(32), "DISABLE_SIGNUPS": "false"}
    for directory in ["main/app-data", "main/meili-data", "screenshots", "backups"]:
        (LOCAL / directory).mkdir(parents=True, exist_ok=True)
    write_env("main", values)
    write_json(LOCAL / "credentials.json", {"email":"karakeep-lab@example.invalid",
             "name":"Karakeep Lab", "password":secrets.token_urlsafe(24)})
    existing = docker("ps", "-a", "--format", "json", capture=True)
    write_json(LOCAL / "containers-before.json", [json.loads(line) for line in existing.splitlines()])
    print("Prepared private per-instance configuration; no credentials printed")

def close_signups(instance):
    values = env_values(instance)
    values["DISABLE_SIGNUPS"] = "true"
    write_env(instance, values)
    compose(instance, "up", "-d", "--no-deps", "web")

def prepare_ocr():
    url = "https://cdn.jsdelivr.net/npm/@tesseract.js-data/eng/4.0.0_best_int/eng.traineddata.gz"
    cache = LOCAL / "main/app-data/ocr-cache"
    cache.mkdir(exist_ok=True)
    target = cache / "eng.traineddata"
    if target.exists():
        raise RuntimeError("OCR model already exists; refusing replacement")
    with urllib.request.urlopen(url, timeout=90) as response:
        compressed = response.read()
    model = gzip.decompress(compressed)
    expected = ROOT / "evidence/20261228-ocr-model.json"
    if expected.exists() and hashlib.sha256(model).hexdigest()!=json.loads(expected.read_text())["sha256"]:
        raise RuntimeError("OCR model does not match recorded experiment checksum")
    target.write_bytes(model)
    target.chmod(0o644)
    write_json(ROOT / "evidence/20261228-ocr-model.json", {
        "url": url, "compressed_sha256": hashlib.sha256(compressed).hexdigest(),
        "sha256": hashlib.sha256(model).hexdigest(), "bytes": len(model),
        "cache_path": "/data/ocr-cache/eng.traineddata"})
    print("Prepared upstream English OCR model in persistent instance cache")

def inspect(instance):
    ids=compose(instance,"ps","-a","-q",capture=True).split()
    data=json.loads(docker("inspect",*ids,capture=True)) if ids else []
    out=[]
    for d in data:
        out.append({"id":d["Id"],"name":d["Name"],"image":d["Image"],
            "state":{k:d["State"].get(k) for k in ["Status","StartedAt","FinishedAt","OOMKilled","ExitCode","Health"]},
            "ports":d["NetworkSettings"].get("Ports"),"mounts":d["Mounts"],
            "memory_limit_bytes":d["HostConfig"]["Memory"],"nano_cpus":d["HostConfig"]["NanoCpus"],
            "restart_count":d["RestartCount"]})
    return out

def backup():
    stamp=time.strftime("%Y%m%dT%H%M%S",time.gmtime())
    dst=LOCAL/"backups"/stamp
    dst.mkdir(mode=0o700)
    compose("main","stop","-t","30","web","chrome","meilisearch")
    try:
        states=inspect("main")
        writers = [x for x in states if any(x["name"].endswith("-"+name+"-1")
                   for name in ["web", "chrome", "meilisearch"])]
        assert len(writers)==3 and all(x["state"]["Status"]=="exited" for x in writers), "Writers did not stop"
        subprocess.run(["sudo","-n","tar","--numeric-owner","-cpf",str(dst/"data.tar"),
                        "-C",str(LOCAL/"main"),"app-data","meili-data"],check=True)
        subprocess.run(["sudo","-n","chown",f"{os.getuid()}:{os.getgid()}",str(dst/"data.tar")],check=True)
        (dst/"data.tar").chmod(0o600)
        shutil.copy2(LOCAL/"main.env",dst/"instance.env")
        shutil.copy2(LOCAL/"credentials.json",dst/"credentials.json")
        digest=hashlib.sha256((dst/"data.tar").read_bytes()).hexdigest()
        record={"created_utc":stamp,"archive":str(dst/"data.tar"),"sha256":digest,
                "bytes":(dst/"data.tar").stat().st_size,"writers_stopped":True,
                "scope":["app-data","meili-data","instance.env","credentials.json"],
                "states":states}
        write_json(dst/"manifest.json",record)
        (LOCAL/"last-backup").write_text(str(dst))
        print(json.dumps({k:record[k] for k in ["created_utc","sha256","bytes","writers_stopped"]}))
    finally:
        compose("main","up","-d")

def restore():
    dst=LOCAL/"restore"
    if dst.exists():
        raise RuntimeError("Restore directory already exists; refusing overwrite")
    backup_dir=Path((LOCAL/"last-backup").read_text().strip())
    manifest=json.loads((backup_dir/"manifest.json").read_text())
    assert hashlib.sha256((backup_dir/"data.tar").read_bytes()).hexdigest()==manifest["sha256"]
    dst.mkdir(mode=0o700)
    subprocess.run(["sudo","-n","tar","--numeric-owner","-xpf",str(backup_dir/"data.tar"),
                    "-C",str(dst)],check=True)
    values={}
    for line in (backup_dir/"instance.env").read_text().splitlines():
        k,v=line.split("=",1); values[k]=v
    values.update(INSTANCE_DIR=str(dst),WEB_PORT=str(INSTANCES["restore"]),DISABLE_SIGNUPS="true")
    write_env("restore",values)
    compose("restore","up","-d")
    print("Restored into independent directory, network and port; business readback still required")

def main():
    p=argparse.ArgumentParser()
    p.add_argument("action",choices=["pull","prepare","prepare-ocr","up","stop","status","restart","close-signups","backup","restore","config-check"])
    p.add_argument("--instance",choices=INSTANCES,default="main")
    a=p.parse_args()
    if a.action=="pull": pull()
    elif a.action=="prepare": prepare()
    elif a.action=="prepare-ocr": prepare_ocr()
    elif a.action=="close-signups": close_signups(a.instance)
    elif a.action=="backup": backup()
    elif a.action=="restore": restore()
    elif a.action=="status": print(json.dumps(inspect(a.instance),indent=2))
    elif a.action=="config-check": compose(a.instance,"config","--quiet")
    elif a.action=="restart": compose(a.instance,"restart","-t","30")
    elif a.action=="stop": compose(a.instance,"stop","-t","30")
    else: compose(a.instance,"up","-d")

if __name__=="__main__":
    main()
