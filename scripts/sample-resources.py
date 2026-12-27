#!/usr/bin/env python3
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import time
from lab import docker

p=argparse.ArgumentParser()
p.add_argument("--seconds",type=int,default=1800)
a=p.parse_args()
root=Path(__file__).resolve().parents[1]
stop=time.monotonic()+a.seconds
out=root/".local/resource-samples.jsonl"
while time.monotonic()<stop and not (root/".local/stop-sampler").exists():
    ids=docker("ps","--filter","label=com.docker.compose.project=kk-lab-main","--format","{{.ID}}",capture=True).split()
    if ids:
        error=None
        try:
            raw=docker("stats","--no-stream","--format","{{json .}}",*ids,capture=True)
        except RuntimeError as exc:
            raw=""
            error=str(exc)
        phase=(root/".local/phase").read_text().strip() if (root/".local/phase").exists() else "startup"
        with out.open("a") as f:
            if error:
                f.write(json.dumps({"at":datetime.now(timezone.utc).isoformat(),"phase":phase,"sample_error":error[:300]})+"\n")
            for line in raw.splitlines():
                f.write(json.dumps({"at":datetime.now(timezone.utc).isoformat(),"phase":phase,**json.loads(line)})+"\n")
    time.sleep(3)
