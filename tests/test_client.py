#!/usr/bin/env python3
import argparse
from datetime import datetime, timezone
import hashlib
import http.cookiejar
import json
import mimetypes
from pathlib import Path
import secrets
import time
import urllib.error
import urllib.parse
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
LOCAL = ROOT / ".local"

class Client:
    def __init__(self, port, credentials_path=None):
        self.base = f"http://127.0.0.1:{port}"
        self.credentials_path = credentials_path or LOCAL / "credentials.json"
        self.jar = http.cookiejar.CookieJar()
        self.http = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(self.jar))
    def call(self, method, path, data=None, raw=None, content_type=None):
        headers = {"Origin": self.base}
        body = raw
        if data is not None:
            body = json.dumps(data).encode()
            headers["Content-Type"] = "application/json"
        elif content_type:
            headers["Content-Type"] = content_type
        req = urllib.request.Request(self.base+path, data=body, method=method, headers=headers)
        try:
            with self.http.open(req, timeout=25) as res:
                blob=res.read()
                typ=res.headers.get("Content-Type","")
                return res.status, json.loads(blob) if "json" in typ and blob else blob
        except urllib.error.HTTPError as e:
            blob=e.read()
            raise RuntimeError(f"{method} {path}: HTTP {e.code} {blob[:400].decode(errors='replace')}") from None
    def login(self):
        cred=json.loads(self.credentials_path.read_text())
        self.call("POST","/api/auth/sign-in/email",{"email":cred["email"],"password":cred["password"]})
        return self.call("GET","/api/v1/users/me")[1]
    def upload(self, path):
        boundary="KKLab"+secrets.token_hex(12)
        typ=mimetypes.guess_type(path.name)[0]
        raw=(f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="{path.name}"\r\nContent-Type: {typ}\r\n\r\n').encode()+path.read_bytes()+f"\r\n--{boundary}--\r\n".encode()
        return self.call("POST","/api/v1/assets",raw=raw,content_type=f"multipart/form-data; boundary={boundary}")[1]

def save(name, value):
    p=LOCAL/name
    p.write_text(json.dumps(value,indent=2,ensure_ascii=False)+"\n")
    p.chmod(0o600)

def event(name, result):
    value={"at":datetime.now(timezone.utc).isoformat(),"test":name,**result}
    with (LOCAL/"test-results.jsonl").open("a") as f:
        f.write(json.dumps(value,ensure_ascii=False)+"\n")
    print(json.dumps(value,ensure_ascii=False),flush=True)

def wait_for(fn, timeout=150):
    deadline=time.monotonic()+timeout
    last=None
    while time.monotonic()<deadline:
        try:
            value=fn()
            if value: return value
        except (RuntimeError,OSError) as e:
            last=str(e)
        time.sleep(2)
    raise RuntimeError(f"Timed out after {timeout}s; last error: {last}")

def ready(c):
    return wait_for(lambda: c.call("GET","/api/health")[0]==200,60)

def bootstrap(c):
    cred=json.loads((LOCAL/"credentials.json").read_text())
    try:
        c.login()
        event("bootstrap",{"result":"existing-account-login","registration_repeated":False})
        return
    except RuntimeError as e:
        if "HTTP 401" not in str(e): raise
    status,result=c.call("POST","/api/auth/sign-up/email",cred)
    assert status==200
    me=c.login()
    save("account.json",{"id":me["id"],"email":me["email"]})
    event("bootstrap",{"result":"pass","role":me.get("role"),"account_created":True})

def registration_closed(c):
    cred=json.loads((LOCAL/"credentials.json").read_text())
    cred.update(email="rejected-user@example.invalid",name="Rejected Synthetic User")
    try:
        c.call("POST","/api/auth/sign-up/email",cred)
    except RuntimeError as e:
        if "HTTP 403" in str(e):
            event("registration-closed",{"result":"pass","status":403});return
        raise
    raise AssertionError("Registration unexpectedly succeeded")

def seed(c):
    if (LOCAL/"objects.json").exists(): raise RuntimeError("Existing seed receipt; verify instead")
    c.login()
    specs={
        "static":{"type":"link","url":"http://fixture:8080/article"},
        "dynamic":{"type":"link","url":"http://fixture:8080/dynamic"},
        "note":{"type":"text","text":"cedarwhale personal synthetic notebook 20261228","title":"KK Lab Note","note":"Initial fictional note"},
    }
    objs={}
    for key,spec in specs.items():
        value=c.call("POST","/api/v1/bookmarks",spec)[1]
        objs[key]={"id":value["id"],"type":spec["type"]}
        save("objects.json",objs)
    for typ,name in [("image","lab.png"),("pdf","lab.pdf")]:
        p=ROOT/"fixtures"/name
        asset=c.upload(p)
        b=c.call("POST","/api/v1/bookmarks",{"type":"asset","assetType":typ,
                "assetId":asset["assetId"],"fileName":name,"title":"KK Lab "+typ})[1]
        objs[typ]={"id":b["id"],"asset_id":asset["assetId"],"type":"asset",
                   "sha256":hashlib.sha256(p.read_bytes()).hexdigest(),"bytes":len(p.read_bytes())}
        save("objects.json",objs)
    c.call("POST",f'/api/v1/bookmarks/{objs["static"]["id"]}/tags',{"tags":[{"tagName":"kk-lab-fictional"}]})
    c.call("PATCH",f'/api/v1/bookmarks/{objs["note"]["id"]}',{"note":"ROUNDTRIP-20261228-A","favourited":True})
    event("seed",{"result":"pass","bookmark_count":len(objs),"assets":["PNG","PDF"],"tags_and_edit":True})

def verify(c,label):
    me=c.login()
    objs=json.loads((LOCAL/"objects.json").read_text())
    result={}
    for key,obj in objs.items():
        b=c.call("GET",f'/api/v1/bookmarks/{obj["id"]}?includeContent=true')[1]
        assert b["id"]==obj["id"]
        if key in ["static","dynamic"]:
            def crawled():
                now=c.call("GET",f'/api/v1/bookmarks/{obj["id"]}?includeContent=true')[1]
                return now if now["content"].get("crawlStatus")=="success" else None
            b=wait_for(crawled,180)
            token="violetcopperstatic" if key=="static" else "quartzotterdynamic"
            content=c.call("GET",f'/api/v1/bookmarks/{obj["id"]}/content?format=text')[1]
            assert token in content["content"], f"Missing crawled token: {key}"
            def indexed():
                data=c.call("GET","/api/v1/bookmarks/search?"+urllib.parse.urlencode({"q":token}))[1]
                return any(x["id"]==obj["id"] for x in data["bookmarks"])
            wait_for(indexed,120)
            screenshot=b["content"].get("screenshotAssetId")
            assert screenshot, f"Missing screenshot: {key}"
            img=c.call("GET",f"/api/v1/assets/{screenshot}")[1]
            assert isinstance(img,bytes) and len(img)>100
            result[key]={"crawl_status":b["content"]["crawlStatus"],"body_token_found":True,
                         "fulltext_search":True,"screenshot_bytes":len(img)}
            if key=="static":
                assert any(t.get("name")=="kk-lab-fictional" for t in b["tags"])
                result[key]["tag_preserved"]=True
        elif key=="note":
            assert b["note"]=="ROUNDTRIP-20261228-A"
            assert b["favourited"]
            result[key]={"edit_preserved":True}
        else:
            blob=c.call("GET",f'/api/v1/assets/{obj["asset_id"]}')[1]
            assert isinstance(blob,bytes)
            assert len(blob)==obj["bytes"] and hashlib.sha256(blob).hexdigest()==obj["sha256"]
            result[key]={"bytes":len(blob),"sha256_match":True}
            if key=="pdf":
                assert "amberbirchattachment" in (b["content"].get("content") or "")
                wait_for(lambda:any(x["id"]==obj["id"] for x in c.call("GET","/api/v1/bookmarks/search?q=amberbirchattachment")[1]["bookmarks"]),120)
                result[key]["extracted_text_search"]=True
    extra_ids=[]
    for receipt in ["ui-probe.json", "ocr-probe.json"]:
        if (LOCAL/receipt).exists():
            probe=json.loads((LOCAL/receipt).read_text())
            b=c.call("GET",f'/api/v1/bookmarks/{probe["id"]}?includeContent=true')[1]
            assert b["id"]==probe["id"]
            if "token" in probe:
                assert probe["token"] in b["content"]["text"]
            if "asset_id" in probe:
                blob=c.call("GET",f'/api/v1/assets/{probe["asset_id"]}')[1]
                assert hashlib.sha256(blob).hexdigest()==objs["image"]["sha256"]
            extra_ids.append(b["id"])
    batch_ids=json.loads((LOCAL/"batch.json").read_text()) if (LOCAL/"batch.json").exists() else []
    for ident in batch_ids:
        b=c.call("GET",f"/api/v1/bookmarks/{ident}")[1]
        assert b["content"]["crawlStatus"]=="success",ident
    if batch_ids:
        wait_for(lambda:any(x["id"]==batch_ids[-1] for x in c.call("GET",f"/api/v1/bookmarks/search?q=batchcedar{len(batch_ids)-1}")[1]["bookmarks"]),120)
    c2=Client(int(c.base.rsplit(":",1)[1]))
    c2.login()
    b=c2.call("GET",f'/api/v1/bookmarks/{objs["note"]["id"]}')[1]
    assert b["note"]=="ROUNDTRIP-20261228-A"
    c2.call("PATCH",f'/api/v1/bookmarks/{objs["note"]["id"]}',{"summary":"SECOND-SESSION-20261228"})
    b=c.call("GET",f'/api/v1/bookmarks/{objs["note"]["id"]}')[1]
    assert b["summary"]=="SECOND-SESSION-20261228"
    anonymous=Client(int(c.base.rsplit(":",1)[1]))
    for path in ["/api/v1/bookmarks",f'/api/v1/assets/{objs["image"]["asset_id"]}']:
        try: anonymous.call("GET",path)
        except RuntimeError as e:
            assert "HTTP 401" in str(e),str(e)
        else: raise AssertionError("Anonymous request was accepted")
    event(label,{"result":"pass","objects":result,"fresh_sessions":2,
                 "two_session_read_write":True,"anonymous_rejected":True,"user_id":me["id"],
                 "verified_bookmarks":len(objs)+len(extra_ids)+len(batch_ids),
                 "batch_retained":len(batch_ids),"port":int(c.base.rsplit(":",1)[1])})

def batch(c,count):
    c.login()
    if (LOCAL/"batch.json").exists(): raise RuntimeError("Batch receipt exists")
    ids=[]
    start=time.monotonic()
    for i in range(count):
        b=c.call("POST","/api/v1/bookmarks",{"type":"link","url":f"http://fixture:8080/batch?id={i}",
                "crawlPriority":"low"})[1]
        ids.append(b["id"]);save("batch.json",ids)
    accepted=time.monotonic()-start
    def finished():
        items=[c.call("GET",f"/api/v1/bookmarks/{ident}")[1] for ident in ids]
        return items if all(x["content"].get("crawlStatus")=="success" for x in items) else None
    wait_for(finished,240)
    token=f"batchcedar{count-1}"
    wait_for(lambda:any(x["id"]==ids[-1] for x in c.call("GET","/api/v1/bookmarks/search?"+urllib.parse.urlencode({"q":token}))[1]["bookmarks"]),120)
    event("batch",{"result":"pass","count":count,"submit_seconds":round(accepted,3),
                   "crawl_and_last_search_seconds":round(time.monotonic()-start,3)})

def main():
    p=argparse.ArgumentParser()
    p.add_argument("action",choices=["bootstrap","registration-closed","seed","verify","batch"])
    p.add_argument("--port",type=int,default=18480)
    p.add_argument("--label",default="functional")
    p.add_argument("--count",type=int,default=20)
    a=p.parse_args()
    if a.port not in [18480,18481]: raise RuntimeError("Only the two lab ports are allowed")
    c=Client(a.port);ready(c)
    if a.action=="bootstrap":bootstrap(c)
    elif a.action=="registration-closed":registration_closed(c)
    elif a.action=="seed":seed(c)
    elif a.action=="verify":verify(c,a.label)
    else:batch(c,a.count)

if __name__=="__main__":
    try:
        main()
    except Exception as exc:
        event("command-failed",{"result":"fail","error":str(exc)})
        raise
