"""Opt-in smoke test for the local Compose deployment. Creates a synthetic project."""

import http.cookiejar
import json
import time
import urllib.request
import uuid

base = "http://localhost:8000"
http = urllib.request.build_opener(
    urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar())
)


def call(path, data=None):
    req = urllib.request.Request(
        base + "/api/" + path,
        None if data is None else json.dumps(data).encode(),
        {"Content-Type": "application/json", "Origin": base},
    )
    with http.open(req, timeout=10) as r:
        return (
            json.load(r)
            if r.headers.get_content_type() == "application/json"
            else r.read()
        )


def key():
    return uuid.uuid4().hex


if __name__ == "__main__":
    for attempt in range(30):
        try:
            with http.open(base, timeout=3) as r:
                assert b"BriefBuddy" in r.read()
            break
        except OSError:
            if attempt == 29:
                raise
            time.sleep(1)
    creds = {"email": key() + "@example.test", "password": key()}
    call("auth/register", creds)
    p = call("projects", {"name": "Synthetic shop", "domain": "E-commerce"})
    path = "projects/" + p["_id"]
    for action, text in [("ingest", "Shoppers can browse products."), ("generate", "")]:
        p = call(
            path,
            {"action": action, "text": text, "key": key(), "version": p["version"]},
        )
    job = call(
        path + "/jobs", {"action": "board", "key": key(), "version": p["version"]}
    )["job"]
    for _ in range(60):
        jobstate = call(path + "/jobs/" + job)
        if jobstate["state"] == "complete":
            break
        assert jobstate["state"] != "failed"
        time.sleep(1)
    assert jobstate["state"] == "complete" and len(jobstate["events"]) == 29
    call("logout", {})
    call("auth/login", creds)
    restored = call(path)
    assert restored["verified"] and len(restored["boards"][-1]["reviews"]) == 7
    assert call(path + "/pdf?board=true").startswith(b"%PDF")
    print("Live project, queue, persistence and board report passed.")
