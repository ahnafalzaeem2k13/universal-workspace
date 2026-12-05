"""Dependency-free BuildPilot checkpoint and demo-scaffolding helpers."""
import json, os, tempfile
from pathlib import Path
from datetime import datetime, timezone

SCHEMA_VERSION = 1

def write_checkpoint(path, state):
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    payload = {"schema_version": SCHEMA_VERSION, "saved_at": datetime.now(timezone.utc).isoformat(), "state": state}
    fd, temp_name = tempfile.mkstemp(dir=target.parent, prefix=target.name + ".", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(payload, handle, indent=2, sort_keys=True)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp_name, target)
    except Exception:
        try: os.unlink(temp_name)
        except FileNotFoundError: pass
        raise
    return target

def read_checkpoint(path):
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    if payload.get("schema_version") != SCHEMA_VERSION or not isinstance(payload.get("state"), dict):
        raise ValueError("Invalid or unsupported BuildPilot checkpoint")
    return payload["state"]

def create_demo_project(root):
    root = Path(root)
    root.mkdir(parents=True, exist_ok=True)
    assets = {
      "index.html": '<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>BuildPilot Demo</title><link rel="stylesheet" href="styles.css"></head><body><main><p>BUILDPILOT / LIVE DEMO</p><h1>Make progress visible.</h1><section><strong id="count">0 / 3 complete</strong><label><input type="checkbox"> Inspect the project</label><label><input type="checkbox"> Build one working slice</label><label><input type="checkbox"> Verify the running app</label><p id="message" role="status">Tick a step to update progress.</p></section></main><script src="app.js"></script></body></html>',
      "styles.css": 'body{margin:0;min-height:100vh;display:grid;place-items:center;background:#101827;color:#edf3ff;font:16px system-ui;padding:24px}main{width:min(680px,100%)}h1{font-size:clamp(2.5rem,8vw,4.5rem)}section{padding:24px;border:1px solid #52627a;border-radius:18px;background:#1b2a40}label{display:block;padding:14px 0}input{accent-color:#38bdf8}#message{color:#7dd3fc}',
      "app.js": "(()=>{const boxes=[...document.querySelectorAll('input[type=checkbox]')];const count=document.getElementById('count');const message=document.getElementById('message');function update(){const n=boxes.filter(x=>x.checked).length;count.textContent=n+' / '+boxes.length+' complete';message.textContent=n===boxes.length?'All steps complete!':'Progress updated.'}boxes.forEach(x=>x.addEventListener('change',update));update()})();"
    }
    for name, body in assets.items(): (root / name).write_text(body, encoding="utf-8")
    return root
