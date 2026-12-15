# gh-dh-issues - Report builder
# Code in English, chat in BM.

import csv
import json
import os
from datetime import datetime, timezone

from app import status as status_store

def myt_now_str():
    # UTC + 8 = MYT
    from datetime import timedelta
    now = datetime.now(timezone.utc) + timedelta(hours=8)
    return now.strftime("%d/%m/%Y %H:%M:%S MYT (%A)")

def account_of(it):
    acc = str(it.get("account", "") or "").strip()
    if acc:
        return acc
    repo = str(it.get("repo", "") or "")
    if "/" in repo:
        return repo.split("/", 1)[0]
    return ""

def norm_text(s):
    # normalized for dedup: lowercase, strip, collapse spaces
    return " ".join(str(s or "").lower().strip().split())

def dedup_key(it):
    return (
        str(it.get("repo", "") or "").lower().strip(),
        norm_text(it.get("title", "")),
        norm_text(it.get("body", "")),
    )

def parse_dt(s):
    try:
        return datetime.strptime(str(s).split(" MYT")[0], "%d/%m/%Y %H:%M:%S")
    except Exception:
        return datetime.max

def dedup_items(items_sorted):
    # group same feedback into 1, keep earliest datetime as main
    groups = []
    seen = {}
    for it in items_sorted:
        k = dedup_key(it)
        if k in seen:
            g = groups[seen[k]]
            g["count"] += 1
            g["items"].append(it)
            if parse_dt(it.get("datetime", "")) < parse_dt(g["main"].get("datetime", "")):
                g["main"] = it
        else:
            seen[k] = len(groups)
            groups.append({"main": it, "count": 1, "items": [it]})
    return groups

def build_report(cfg, items):
    # items: list of dict {source, account, repo, datetime, author, title, body, url, kind}
    # sort by account > source > repo > parsed datetime (BUG-01 fix: was string sort, DD/MM/YYYY sorted wrong)
    items_sorted = sorted(items, key=lambda x: (account_of(x), str(x.get("source", "")), str(x.get("repo", "")), parse_dt(x.get("datetime", ""))))
    raw_total = len(items_sorted)
    groups = dedup_items(items_sorted)
    status_data = status_store.load_status(cfg)
    out_folder = cfg["output"].get("folder", "output")
    os.makedirs(out_folder, exist_ok=True)
    ts = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    fname = "feedback-" + ts + ".md"
    fpath = os.path.join(out_folder, fname)
    lines = []
    lines.append("# gh-dh-issues - Feedback Report")
    lines.append("")
    lines.append("Generated: " + myt_now_str())
    lines.append("Sorted by: Account > GH / DH > repo > datetime")
    lines.append("Total: " + str(len(groups)) + " groups")
    lines.append("Raw: " + str(raw_total) + " items")
    lines.append("Dedup: same repo + normalized title + normalized body grouped into 1")
    lines.append("")
    n = int(cfg["output"].get("nombor_mula", 1))
    cur_account = None
    cur_source = None
    cur_repo = None
    for g in groups:
        it = g["main"]
        acc = account_of(it)
        src = str(it.get("source", ""))
        repo = str(it.get("repo", ""))
        if acc != cur_account or src != cur_source:
            lines.append("## " + acc + " - " + src)
            lines.append("")
            cur_account = acc
            cur_source = src
            cur_repo = None
        if repo != cur_repo:
            lines.append("### " + repo)
            lines.append("")
            cur_repo = repo
        dup = ""
        if g["count"] > 1:
            dup = " [x" + str(g["count"]) + " same feedback]"
        st = status_store.get_status_for(cfg, status_data, it.get("repo", ""), it.get("title", ""), it.get("body", ""))
        g["status"] = st
        lines.append(str(n) + ". [" + str(it.get("datetime", "")) + "] [" + str(it.get("kind", "")) + "] " + str(it.get("author", "")) + " - " + str(it.get("title", "")) + dup + " [status: " + st + "]")
        lines.append("")
        body = str(it.get("body", "")).strip()
        if body:
            lines.append(body)
            lines.append("")
        if it.get("url"):
            lines.append("Link: " + str(it.get("url")))
            lines.append("")
        if g["count"] > 1:
            lines.append("Same feedback also seen in:")
            for other in g["items"]:
                if other is it:
                    continue
                if other.get("url"):
                    lines.append("- [" + str(other.get("datetime", "")) + "] [" + str(other.get("source", "")) + "] " + str(other.get("url")))
            lines.append("")
        lines.append("---")
        lines.append("")
        n += 1
    with open(fpath, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    # No.4 export: same timestamp .json + .csv, one row per group
    base = fpath[:-3] if fpath.endswith(".md") else fpath
    jpath = base + ".json"
    cpath = base + ".csv"
    jdata = []
    for idx, g in enumerate(groups, start=1):
        it = g["main"]
        jdata.append({
            "nombor": idx,
            "datetime": str(it.get("datetime", "")),
            "source": str(it.get("source", "")),
            "account": account_of(it),
            "repo": str(it.get("repo", "")),
            "kind": str(it.get("kind", "")),
            "author": str(it.get("author", "")),
            "title": str(it.get("title", "")),
            "body": str(it.get("body", "") or ""),
            "count": int(g["count"]),
            "status": str(g.get("status", "planned")),
            "url": str(it.get("url", "") or ""),
            "also_seen": [{"datetime": str(o.get("datetime", "")), "source": str(o.get("source", "")), "url": str(o.get("url", "") or "")} for o in g["items"] if o is not it],
        })
    with open(jpath, "w", encoding="utf-8") as f:
        json.dump({"generated": myt_now_str(), "total_groups": len(groups), "raw_total": raw_total, "groups": jdata}, f, ensure_ascii=False, indent=2)
    with open(cpath, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["nombor", "datetime", "source", "repo", "kind", "author", "title", "count", "status", "url"])
        for row in jdata:
            w.writerow([row["nombor"], row["datetime"], row["source"], row["repo"], row["kind"], row["author"], row["title"], row["count"], row["status"], row["url"]])
    return fpath
