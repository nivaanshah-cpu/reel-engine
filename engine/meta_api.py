"""Shared Instagram Graph API bits (Facebook-login flavour: graph.facebook.com + rupload.facebook.com)."""
import os, time
import requests

VERSION = os.environ.get("GRAPH_VERSION", "v24.0")
GRAPH = f"https://graph.facebook.com/{VERSION}"
RUPLOAD = f"https://rupload.facebook.com/ig-api-upload/{VERSION}"


def get(path, tok, **params):
    r = requests.get(f"{GRAPH}/{path}", params={**params, "access_token": tok}, timeout=60)
    if r.status_code != 200:
        raise RuntimeError(f"GET {path}: {r.status_code} {r.text[:300]}")
    return r.json()


def post(path, tok, **data):
    r = requests.post(f"{GRAPH}/{path}", data={**data, "access_token": tok}, timeout=120)
    if r.status_code != 200:
        raise RuntimeError(f"POST {path}: {r.status_code} {r.text[:300]}")
    return r.json()


def wait_container(cid, tok, timeout=900):
    t0 = time.time()
    while time.time() - t0 < timeout:
        s = get(cid, tok, fields="status_code,status")
        if s.get("status_code") == "FINISHED": return s
        if s.get("status_code") in ("ERROR", "EXPIRED"): raise RuntimeError(f"container {cid}: {s}")
        time.sleep(10)
    raise TimeoutError(f"container {cid} not ready after {timeout}s")
