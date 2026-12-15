# gh-dh-issues - Report builder
# Code in English, chat in BM.

import os
from datetime import datetime, timezone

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

def build_report(cfg, items):
    # items: list of dict {source, account, repo, datetime, author, title, body, url, kind}
    # sort by account > source > repo > datetime
    items_sorted = sorted(items, key=lambda x: (account_of(x), str(x.get("source", "")), str(x.get("repo", "")), str(x.get("datetime", ""))))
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
    lines.append("Total: " + str(len(items_sorted)))
    lines.append("")
    n = int(cfg["output"].get("nombor_mula", 1))
    cur_account = None
    cur_source = None
    cur_repo = None
    for it in items_sorted:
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
        lines.append(str(n) + ". [" + str(it.get("datetime", "")) + "] [" + str(it.get("kind", "")) + "] " + str(it.get("author", "")) + " - " + str(it.get("title", "")))
        lines.append("")
        body = str(it.get("body", "")).strip()
        if body:
            lines.append(body)
            lines.append("")
        if it.get("url"):
            lines.append("Link: " + str(it.get("url")))
            lines.append("")
        lines.append("---")
        lines.append("")
        n += 1
    with open(fpath, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    return fpath
