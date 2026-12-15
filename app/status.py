# gh-dh-issues - Group status store
# Code in English, chat in BM.

import json
import os
from datetime import datetime, timezone

VALID_STATUS = ("planned", "doing", "done")

def status_path(cfg):
    out_folder = cfg["output"].get("folder", "output")
    return os.path.join(out_folder, "status.json")

def norm_text(s):
    return " ".join(str(s or "").lower().strip().split())

def dedup_key_for(repo, title, body):
    return "|".join([
        str(repo or "").lower().strip(),
        norm_text(title),
        norm_text(body),
    ])

def load_status(cfg):
    path = status_path(cfg)
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
            if isinstance(data, dict):
                return data
    except Exception:
        pass
    return {}

def save_status(cfg, data):
    path = status_path(cfg)
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2, sort_keys=True)
    return path

def get_status_for(cfg, data, repo, title, body):
    k = dedup_key_for(repo, title, body)
    entry = data.get(k)
    if isinstance(entry, dict):
        st = str(entry.get("status", "planned"))
        if st in VALID_STATUS:
            return st
    return "planned"

def set_status_for(cfg, repo, title, body, status):
    st = str(status or "").lower().strip()
    if st not in VALID_STATUS:
        return None, "ERROR: status must be planned / doing / done"
    data = load_status(cfg)
    k = dedup_key_for(repo, title, body)
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    data[k] = {"status": st, "updated": now, "repo": str(repo or "")}
    path = save_status(cfg, data)
    return path, None
