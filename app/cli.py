# dhgh-mgr - CLI
# Code in English, chat in BM.
# Usage:
#   python -m app.cli fetch -s dh -m dec -y 2026 --tz +8
#   python -m app.cli account list
#   python -m app.cli account add --source gh --name myname --token PASTE_HERE
#   python -m app.cli account remove --source gh --name myname

import argparse
import copy
import getpass
import os
import sys
from datetime import datetime, timedelta

import yaml

from app import gh_client, dh_client, manifest
from app.report import build_report
from app import status as status_store
from app import upload as upload_mod

CONFIG_PATH = "/app/config.yaml"
LOCAL_CONFIG_PATH = "config.yaml"

MONTHS = {
    "jan": 1, "january": 1, "1": 1, "01": 1,
    "feb": 2, "february": 2, "2": 2, "02": 2,
    "mar": 3, "march": 3, "3": 3, "03": 3,
    "apr": 4, "april": 4, "4": 4, "04": 4,
    "may": 5, "5": 5, "05": 5,
    "jun": 6, "june": 6, "6": 6, "06": 6,
    "jul": 7, "july": 7, "7": 7, "07": 7,
    "aug": 8, "august": 8, "8": 8, "08": 8,
    "sep": 9, "september": 9, "9": 9, "09": 9,
    "oct": 10, "october": 10, "10": 10,
    "nov": 11, "november": 11, "11": 11,
    "dec": 12, "december": 12, "12": 12,
}
from app import webcat

def config_path():
    env = os.environ.get("DHGH_MGR_CONFIG")
    if env:
        return env
    return CONFIG_PATH if os.path.exists(CONFIG_PATH) else LOCAL_CONFIG_PATH

def load_config():
    path = config_path()
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)

def save_config(cfg):
    path = config_path()
    with open(path, "w", encoding="utf-8") as f:
        yaml.safe_dump(cfg, f, allow_unicode=True, sort_keys=False)

def norm_source(v):
    if not v:
        return "all"
    t = str(v).lower()
    if t in ("gh", "github"):
        return "GH"
    if t in ("dh", "dockerhub", "docker-hub", "docker_hub"):
        return "DH"
    return "all"

def norm_kind(source):
    # "gh" -> "github", "dh" -> "dockerhub"
    t = str(source or "").lower()
    if t in ("gh", "github"):
        return "github"
    if t in ("dh", "dockerhub", "docker-hub", "docker_hub"):
        return "dockerhub"
    return ""

def parse_tz(v):
    if v is None or str(v).strip() == "":
        return 8
    t = str(v).strip().upper()
    if t in ("MYT", "MY", "MALAYSIA", "KUALA LUMPUR", "KL"):
        return 8
    if t in ("UTC", "GMT", "Z"):
        return 0
    try:
        return int(t.replace("UTC", "").replace("GMT", ""))
    except Exception:
        return 8

def convert_dt(dt_str, tz_offset):
    if not dt_str:
        return ""
    s = str(dt_str).strip()
    try:
        if s.endswith("Z"):
            dt = datetime.strptime(s, "%Y-%m-%dT%H:%M:%S.%fZ") if "." in s else datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ")
        else:
            dt = datetime.fromisoformat(s.replace("Z", "+00:00"))
            dt = dt.replace(tzinfo=None)
        dt2 = dt + timedelta(hours=int(tz_offset))
        label = "MYT" if int(tz_offset) == 8 else ("UTC" if int(tz_offset) == 0 else "UTC+" + str(int(tz_offset)))
        return dt2.strftime("%d/%m/%Y %H:%M:%S") + " " + label + " (" + dt2.strftime("%A") + ")"
    except Exception:
        return s

def match_date(dt_str, month, year):
    if not month and not year:
        return True
    try:
        y = int(str(dt_str)[:4])
        m = int(str(dt_str)[5:7])
    except Exception:
        return False
    if year and y != int(year):
        return False
    if month:
        mm = MONTHS.get(str(month).lower())
        if mm and m != mm:
            return False
    return True

def get_accounts(cfg, kind):
    # kind = "github" or "dockerhub"
    # If config.yaml has accounts:, use it. Otherwise, use the 1 legacy account.
    try:
        lst = cfg.get("accounts", {}).get(kind, [])
        if lst:
            out = []
            for a in lst:
                out.append({"name": str(a.get("name", "")), "token": str(a.get("token", ""))})
            return [a for a in out if a["name"]]
    except Exception:
        pass
    if kind == "github":
        return [{"name": str(cfg.get("user", {}).get("github_username", "")), "token": str(cfg.get("github", {}).get("token", ""))}]
    return [{"name": str(cfg.get("user", {}).get("dockerhub_username", "")), "token": str(cfg.get("dockerhub", {}).get("token", ""))}]

def sub_cfg(cfg, kind, acc):
    c2 = copy.deepcopy(cfg)
    if kind == "github":
        c2["user"]["github_username"] = acc["name"]
        c2["github"]["token"] = acc["token"]
    else:
        c2["user"]["dockerhub_username"] = acc["name"]
        c2["dockerhub"]["token"] = acc["token"]
    return c2

def mask_token(token):
    # Never print token value. Show presence + length only.
    t = str(token or "")
    if not t:
        return "no token"
    return "token present, length=" + str(len(t))

def cmd_account_list(args, cfg):
    print("dhgh-mgr 1.2.1 - ACCOUNT LIST")
    has_block = bool(cfg.get("accounts"))
    print("accounts block: " + ("yes" if has_block else "no (using legacy single account)"))
    for kind in ("github", "dockerhub"):
        label = "GH" if kind == "github" else "DH"
        print("## " + label)
        for acc in get_accounts(cfg, kind):
            print("- " + acc["name"] + " | " + mask_token(acc["token"]))
    print("DONE - account list OK")
    return 0

def cmd_account_add(args, cfg):
    kind = norm_kind(getattr(args, "source", ""))
    name = str(getattr(args, "name", "") or "").strip()
    if not kind:
        print("ERROR: --source must be gh or dh")
        return 1
    if not name:
        print("ERROR: --name is required")
        return 1
    token = str(getattr(args, "token", "") or "").strip()
    if not token:
        # Prompt without echo. Never print token.
        try:
            token = getpass.getpass("Paste token for " + name + " (input hidden): ").strip()
        except Exception:
            token = ""
    if not token:
        print("ERROR: token is empty, account not added")
        return 1
    if "accounts" not in cfg or not isinstance(cfg.get("accounts"), dict):
        cfg["accounts"] = {}
    if kind not in cfg["accounts"] or not isinstance(cfg["accounts"].get(kind), list):
        cfg["accounts"][kind] = []
    found = False
    for a in cfg["accounts"][kind]:
        if str(a.get("name", "")).lower() == name.lower():
            a["token"] = token
            found = True
            break
    if not found:
        cfg["accounts"][kind].append({"name": name, "token": token})
    save_config(cfg)
    print("dhgh-mgr 1.2.1 - ACCOUNT ADD")
    print(("Updated" if found else "Added") + " account: " + name + " source=" + ("GH" if kind == "github" else "DH"))
    print("Token saved to config.yaml, value hidden. " + mask_token(token))
    print("DONE - account add OK")
    return 0

def cmd_account_remove(args, cfg):
    kind = norm_kind(getattr(args, "source", ""))
    name = str(getattr(args, "name", "") or "").strip()
    if not kind:
        print("ERROR: --source must be gh or dh")
        return 1
    if not name:
        print("ERROR: --name is required")
        return 1
    lst = cfg.get("accounts", {}).get(kind, [])
    before = len(lst)
    cfg.setdefault("accounts", {})[kind] = [a for a in lst if str(a.get("name", "")).lower() != name.lower()]
    if len(cfg["accounts"][kind]) == before:
        print("ERROR: account not found in accounts block: " + name)
        return 1
    save_config(cfg)
    print("dhgh-mgr 1.2.1 - ACCOUNT REMOVE")
    print("Removed account: " + name + " source=" + ("GH" if kind == "github" else "DH"))
    print("DONE - account remove OK")
    return 0


def cmd_health(args, cfg):
    # Health check: config + token presence + output writable + GH/DH API reachable.
    # Never prints token values. Shows length only.
    print("dhgh-mgr 1.2.1 - HEALTH")
    ok = True
    # Check 1: config file exists
    cfg_path = config_path()
    if os.path.exists(cfg_path):
        print("OK - config file exists: " + cfg_path)
    else:
        print("FAIL - config file missing: " + cfg_path)
        ok = False
    # Check 2: tokens present (length only)
    for kind, label in (("github", "GH"), ("dockerhub", "DH")):
        accs = get_accounts(cfg, kind)
        if not accs:
            print("FAIL - no " + label + " account in config")
            ok = False
            continue
        for acc in accs:
            tok = str(acc.get("token", ""))
            if tok:
                print("OK - " + label + " account " + acc["name"] + " token present, length=" + str(len(tok)))
            else:
                print("FAIL - " + label + " account " + acc["name"] + " token missing")
                ok = False
    # Check 3: output folder writable
    out_folder = str(cfg.get("output", {}).get("folder", "output"))
    try:
        os.makedirs(out_folder, exist_ok=True)
        test_path = os.path.join(out_folder, ".health-test")
        open(test_path, "w", encoding="utf-8").write("ok")
        os.remove(test_path)
        print("OK - output folder writable: " + out_folder)
    except Exception as e:
        print("FAIL - output folder not writable: " + out_folder + " error=" + str(e))
        ok = False
    # Check 4: GH / DH API reachable (list repos, count only)
    for kind, label, client_fn in (("github", "GH", gh_client.list_repos), ("dockerhub", "DH", dh_client.list_repos)):
        try:
            for acc in get_accounts(cfg, kind):
                c2 = sub_cfg(cfg, kind, acc)
                res = client_fn(c2)
                if res.get("error"):
                    print("FAIL - " + label + " API " + acc["name"] + " error=" + str(res.get("error"))[:100])
                    ok = False
                else:
                    print("OK - " + label + " API " + acc["name"] + " reachable, repos=" + str(len(res.get("repos", []))))
        except Exception as e:
            print("FAIL - " + label + " API exception=" + str(e)[:100])
            ok = False
    print("STATUS: " + ("HEALTHY" if ok else "UNHEALTHY"))
    print("DONE - health OK" if ok else "DONE - health FAIL")
    return 0 if ok else 1

def cmd_list(args, cfg):
    src = norm_source(args.source)
    list_search = str(getattr(args, "search", "") or "").lower().strip()
    list_label = str(getattr(args, "label", "") or "").lower().strip()
    tz_offset = parse_tz(getattr(args, "tz", "+8"))
    account_filter = getattr(args, "account", None)
    print("dhgh-mgr 1.2.1 - LIST")
    print("source: " + src + " account=" + str(account_filter or "") + " tz=UTC" + ("+" if tz_offset >= 0 else "") + str(tz_offset))
    if src in ("GH", "all"):
        for acc in get_accounts(cfg, "github"):
            if account_filter and str(acc["name"]).lower() != str(account_filter).lower():
                continue
            c2 = sub_cfg(cfg, "github", acc)
            res = gh_client.list_repos(c2)
            print("## " + acc["name"] + " - GH")
            if res.get("error"):
                print("GH ERROR: " + str(res.get("error")) + " " + str(res.get("body", ""))[:200])
            else:
                repos = res["repos"]
                if list_search:
                    repos = [r for r in repos if list_search in str(r.get("full_name", "")).lower()]
                if list_label:
                    repos = [r for r in repos if list_label in " ".join(str(x) for x in (r.get("topics") or [])).lower()]
                print("GH repos: " + str(len(repos)) + (" filter search=" + list_search if list_search else "") + (" filter label=" + list_label if list_label else ""))
                for r in repos:
                    print("- " + str(r.get("full_name")) + " | updated: " + convert_dt(str(r.get("updated_at")), tz_offset) + " | private: " + str(r.get("private")))
    if src in ("DH", "all") and list_label:
        print("NOTE: DH repos have no topics, --label filter applies to GH only")
    if src in ("DH", "all"):
        for acc in get_accounts(cfg, "dockerhub"):
            if account_filter and str(acc["name"]).lower() != str(account_filter).lower():
                continue
            c2 = sub_cfg(cfg, "dockerhub", acc)
            res = dh_client.list_repos(c2)
            print("## " + acc["name"] + " - DH")
            if res.get("error"):
                print("DH ERROR: " + str(res.get("error")) + " " + str(res.get("body", ""))[:200])
            else:
                repos = res["repos"]
                if list_search:
                    repos = [r for r in repos if list_search in (str(r.get("namespace", "")) + "/" + str(r.get("name", ""))).lower()]
                print("DH repos: " + str(len(repos)) + (" filter search=" + list_search if list_search else ""))
                for r in repos:
                    print("- " + str(r.get("namespace")) + "/" + str(r.get("name")) + " | star: " + str(r.get("star_count")) + " | pull: " + str(r.get("pull_count")) + " | updated: " + convert_dt(str(r.get("last_updated")), tz_offset))
    print("DONE - list OK")
    return 0

def collect_all(cfg, source="all", month=None, year=None, tz_offset=8, repo_filter=None, account_filter=None):
    src = norm_source(source)
    items = []
    failed = []
    if src in ("GH", "all") and cfg["github"].get("enabled"):
        for acc in get_accounts(cfg, "github"):
            if account_filter and str(acc["name"]).lower() != str(account_filter).lower():
                continue
            c2 = sub_cfg(cfg, "github", acc)
            repos = gh_client.list_repos(c2)
            if repos.get("error"):
                print("GH ERROR: " + str(repos.get("error")) + " " + str(repos.get("body", ""))[:200] + " account=" + str(acc["name"]))
                failed.append("GH list_repos account=" + str(acc["name"]) + " error=" + str(repos.get("error")))
                continue
            for repo in repos["repos"]:
                if repo_filter and str(repo.get("name", "")).lower() != str(repo_filter).lower() and str(repo.get("full_name", "")).lower() != str(repo_filter).lower():
                    continue
                owner = repo.get("owner", {}).get("login") or acc["name"]
                name = repo.get("name")
                iss = gh_client.list_issues(c2, owner, name)
                if iss.get("error"):
                    print("GH ERROR: " + str(iss.get("error")) + " " + str(iss.get("body", ""))[:200] + " repo=" + str(repo.get("full_name")))
                    failed.append("GH list_issues repo=" + str(repo.get("full_name")) + " error=" + str(iss.get("error")))
                    continue
                for i in iss["issues"]:
                    raw = str(i.get("created_at", ""))
                    if not match_date(raw, month, year):
                        continue
                    items.append({"source": "GH", "account": acc["name"], "repo": str(repo.get("full_name")), "datetime": convert_dt(raw, tz_offset), "author": str(i.get("user", {}).get("login", "")), "title": str(i.get("title", "")), "body": str(i.get("body", "") or ""), "url": str(i.get("html_url", "")), "kind": "issue state=" + str(i.get("state", ""))})
                    comments = gh_client.list_issue_comments(c2, owner, name, i.get("number"))
                    for c in comments:
                        raw2 = str(c.get("created_at", ""))
                        if not match_date(raw2, month, year):
                            continue
                        items.append({"source": "GH", "account": acc["name"], "repo": str(repo.get("full_name")), "datetime": convert_dt(raw2, tz_offset), "author": str(c.get("user", {}).get("login", "")), "title": "Comment on issue #" + str(i.get("number")) + " " + str(i.get("title", "")), "body": str(c.get("body", "") or ""), "url": str(c.get("html_url", "")), "kind": "issue-comment"})
    if src in ("DH", "all") and cfg["dockerhub"].get("enabled"):
        for acc in get_accounts(cfg, "dockerhub"):
            if account_filter and str(acc["name"]).lower() != str(account_filter).lower():
                continue
            c2 = sub_cfg(cfg, "dockerhub", acc)
            repos = dh_client.list_repos(c2)
            if repos.get("error"):
                print("DH ERROR: " + str(repos.get("error")) + " " + str(repos.get("body", ""))[:200] + " account=" + str(acc["name"]))
                failed.append("DH list_repos account=" + str(acc["name"]) + " error=" + str(repos.get("error")))
                continue
            for repo in repos["repos"]:
                if repo_filter and str(repo.get("name", "")).lower() != str(repo_filter).lower() and (str(repo.get("namespace", "")) + "/" + str(repo.get("name", ""))).lower() != str(repo_filter).lower():
                    continue
                ns = repo.get("namespace") or acc["name"]
                name = repo.get("name")
                full = str(ns) + "/" + str(name)
                cres = dh_client.list_repo_comments(c2, ns, name)
                if cres.get("error"):
                    print("DH ERROR: " + str(cres.get("error")) + " " + str(cres.get("body", ""))[:200] + " repo=" + full)
                    failed.append("DH list_repo_comments repo=" + full + " error=" + str(cres.get("error")))
                comments = cres.get("comments", []) if not cres.get("error") else []
                for c in comments:
                    raw = str(c.get("created_at", ""))
                    if not match_date(raw, month, year):
                        continue
                    items.append({"source": "DH", "account": acc["name"], "repo": full, "datetime": convert_dt(raw, tz_offset), "author": str(c.get("user", "")), "title": "DH comment on " + full, "body": str(c.get("comment", "") or ""), "url": "", "kind": "dh-comment"})
                if match_date(str(repo.get("last_updated", "")), month, year):
                    items.append({"source": "DH", "account": acc["name"], "repo": full, "datetime": convert_dt(str(repo.get("last_updated", "")), tz_offset), "author": str(ns), "title": "DH repo " + full + " star=" + str(repo.get("star_count")) + " pull=" + str(repo.get("pull_count")), "body": str(repo.get("description", "") or ""), "url": "https://hub.docker.com/r/" + full, "kind": "dh-repo-info"})
    if failed:
        print("Failed repos: " + str(len(failed)))
        for f in failed:
            print("- " + f)
    return items

def match_label_search(it, label, search):
    # label = kind substring, search = title + body substring, case-insensitive
    if label:
        if str(label).lower() not in str(it.get("kind", "")).lower():
            return False
    if search:
        hay = (str(it.get("title", "")) + " " + str(it.get("body", ""))).lower()
        if str(search).lower() not in hay:
            return False
    return True

def cmd_fetch(args, cfg):
    src = norm_source(getattr(args, "source", "all"))
    month = getattr(args, "month", None)
    year = getattr(args, "year", None)
    tz_offset = parse_tz(getattr(args, "tz", "+8"))
    repo_filter = getattr(args, "repo", None)
    account_filter = getattr(args, "account", None)
    print("dhgh-mgr 1.2.1 - FETCH source=" + src + " month=" + str(month or "") + " year=" + str(year or "") + " repo=" + str(repo_filter or "") + " tz=UTC" + ("+" if tz_offset >= 0 else "") + str(tz_offset))
    items = collect_all(cfg, source=src, month=month, year=year, tz_offset=tz_offset, repo_filter=repo_filter, account_filter=account_filter)
    label = getattr(args, "label", None)
    search = getattr(args, "search", None)
    if label or search:
        items = [it for it in items if match_label_search(it, label, search)]
        print("Filter: label=" + str(label or "") + " search=" + str(search or "") + " filtered items=" + str(len(items)))
    print("Total quoted items: " + str(len(items)))
    fpath = build_report(cfg, items)
    print("Report ready: " + fpath)
    return 0


def cmd_status_list(args, cfg):
    data = status_store.load_status(cfg)
    print("dhgh-mgr 1.2.1 - STATUS LIST")
    if not data:
        print("No status entries yet. New groups default to planned.")
    for k in sorted(data.keys()):
        e = data[k]
        print("- " + str(e.get("repo", "")) + " | status=" + str(e.get("status", "planned")) + " | updated=" + str(e.get("updated", "")))
        print("  key=" + k[:120])
    print("DONE - status list OK")
    return 0

def cmd_status_set(args, cfg):
    repo = str(getattr(args, "repo", "") or "").strip()
    title = str(getattr(args, "title", "") or "").strip()
    st = str(getattr(args, "status", "") or "").strip()
    body = str(getattr(args, "body", "") or "").strip()
    if not repo or not title or not st:
        print("ERROR: --repo, --title, --status are required")
        return 1
    if not body:
        print("ERROR: --body is required, empty body would collide with other groups with same title")
        return 1
    path, err = status_store.set_status_for(cfg, repo, title, body, st)
    if err:
        print(err)
        return 1
    print("dhgh-mgr 1.2.1 - STATUS SET")
    print("repo=" + repo + " title=" + title + " status=" + st.lower().strip())
    print("Saved: " + str(path))
    print("DONE - status set OK")
    return 0

def cmd_manifest_build(args, cfg):
    import os
    root = os.getcwd()
    out = getattr(args, "file", "") or "docs/frontpage.json"
    if not os.path.isabs(out):
        out = os.path.join(root, out)
    # GATE CHECKPOINT 1 - block early if no OpenAI-standard LLM. No silent regex fallback.
    try:
        data = manifest.build_manifest_multi(root, out, cfg)
    except manifest.LlmBlocked as e:
        print("BLOCKED - manifest build cannot continue")
        print("REASON: " + str(e))
        print("FIX 1: Check Ollama is running, or pull model: ollama pull hermes3:3b")
        print("FIX 2: Or write manifest manually - format + sample here: docs/frontpage.sample.json")
        print("FIX 3: Then run: ./issues manifest push --source all --file ./docs/frontpage.json")
        return 1
    print("dhgh-mgr - MANIFEST BUILD")
    print("Wrote: " + out)
    print("Project: " + str(data.get("project")))
    print("Description: " + str(data.get("shared", {}).get("description")))
    print("Description bytes: " + str(len(str(data.get("shared", {}).get("description")).encode("utf-8"))) + " max DH 100")
    print("Homepage: " + str(data.get("shared", {}).get("homepage")))
    print("Topics: " + ", ".join(data.get("shared", {}).get("topics") or []))
    print("DONE - manifest build OK")
    return 0

def cmd_manifest_push(args, cfg):
    import os, json, urllib.request, urllib.error
    fpath = getattr(args, "file", "") or "docs/frontpage.json"
    if not os.path.isabs(fpath):
        fpath = os.path.join(os.environ.get("PWD") or os.getcwd(), fpath)
    fpath = os.path.normpath(fpath)
    # Project root follows the manifest, not cwd, so any Lazy Collections
    # project can be pushed from anywhere: docs/frontpage.json -> project root.
    parent = os.path.dirname(fpath)
    root = os.path.dirname(parent) if os.path.basename(parent) == "docs" else parent
    print("Manifest: " + fpath)
    print("Project root: " + root)
    src = norm_source(getattr(args, "source", "all"))
    dry = bool(getattr(args, "dry_run", False))
    def pick_account(block, user_key, token_block):
        # BUG-04 fix C--B--A: --account picks, else first in accounts block, else legacy.
        want = str(getattr(args, "account", "") or "").strip().lower()
        block_list = cfg.get("accounts", {}).get(block, []) or []
        if block_list:
            if want:
                for a in block_list:
                    if str(a.get("name", "")).lower() == want:
                        return str(a.get("name", "")), str(a.get("token", ""))
                print("ERROR: account not found in accounts block: " + str(getattr(args, "account", "")))
                return None
            first = block_list[0]
            return str(first.get("name", "")), str(first.get("token", ""))
        return str(cfg.get("user", {}).get(user_key, "")), str(cfg.get(token_block, {}).get("token", ""))
    data = manifest.load_manifest(fpath)
    res = manifest.resolve_manifest(data, root)
    errs = manifest.validate_manifest(res)
    print("dhgh-mgr - MANIFEST PUSH source=" + src + " dry_run=" + str(dry))
    print("Name: " + res.get("name"))
    gh_res = res.get("github") or {}
    dh_res = res.get("dockerhub") or {}
    print("GH description: " + str(gh_res.get("description")))
    print("GH homepage: " + str(gh_res.get("homepage")))
    print("GH topics: " + ", ".join(gh_res.get("topics") or []))
    print("GH overview: " + str(gh_res.get("overview_file")) + " " + str(len((gh_res.get("overview") or "").encode("utf-8"))) + " bytes")
    print("DH description: " + str(dh_res.get("description")))
    print("DH categories: " + ", ".join(dh_res.get("categories") or []))
    print("DH overview: " + str(dh_res.get("overview_file")) + " " + str(len((dh_res.get("overview") or "").encode("utf-8"))) + " bytes max 25000")
    if errs:
        print("VALIDATION FAILED:")
        for e in errs:
            print("- " + e)
        return 1
    print("VALIDATION OK - all rules pass")
    if dry:
        print("DRY RUN - nothing sent to GH or DH")
        print("DONE - manifest push dry-run OK")
        return 0
    if src in ("GH", "all"):
        gh_pick = pick_account("github", "github_username", "github")
        if gh_pick is None:
            return 1
        gh_user, gh_token = gh_pick
        print("GH account: " + gh_user)
        if not gh_token:
            print("ERROR: GH token empty for account " + gh_user)
            return 1
        repo = res.get("name")
        base = "https://api.github.com/repos/" + gh_user + "/" + repo
        hdr = {"Authorization": "token " + gh_token, "Accept": "application/vnd.github+json", "Content-Type": "application/json"}
        def gh_call(method, url, body=None):
            req = urllib.request.Request(url, data=json.dumps(body).encode() if body is not None else None, headers=hdr, method=method)
            try:
                r = urllib.request.urlopen(req, timeout=60)
                return r.status, json.loads(r.read() or b"{}")
            except urllib.error.HTTPError as e:
                print("GH FAILED " + method + " " + str(e.code) + " " + e.read().decode()[:500])
                return e.code, {}
        gh_cfg = res.get("github") or {}
        s, out = gh_call("PATCH", base, {"description": gh_cfg.get("description"), "homepage": gh_cfg.get("homepage"), "has_issues": gh_cfg.get("has_issues", True), "has_projects": gh_cfg.get("has_projects", True), "has_wiki": gh_cfg.get("has_wiki", False), "has_discussions": gh_cfg.get("has_discussions", False), "has_downloads": gh_cfg.get("has_downloads", True)})
        print("GH PATCH STATUS: " + str(s))
        s2, out2 = gh_call("PUT", base + "/topics", {"names": gh_cfg.get("topics") or []})
        print("GH TOPICS STATUS: " + str(s2) + " " + str(out2.get("names")))
    if src in ("DH", "all"):
        dh_pick = pick_account("dockerhub", "dockerhub_username", "dockerhub")
        if dh_pick is None:
            return 1
        dh_user, dh_token = dh_pick
        print("DH account: " + dh_user)
        if not dh_token:
            print("ERROR: DH token empty for account " + dh_user)
            return 1
        login_req = urllib.request.Request("https://hub.docker.com/v2/users/login/", data=json.dumps({"username": dh_user, "password": dh_token}).encode(), headers={"Content-Type": "application/json"}, method="POST")
        try:
            jwt = json.loads(urllib.request.urlopen(login_req, timeout=60).read())["token"]
            print("DH LOGIN OK")
            cat_names = {"developer-tools": "Developer tools", "integration-and-delivery": "Integration & delivery", "api-management": "API management", "monitoring-and-observability": "Monitoring & observability", "security": "Security", "networking": "Networking", "languages-and-frameworks": "Languages & frameworks", "machine-learning-and-ai": "Machine learning & AI", "data-science": "Data science", "web-servers": "Web servers", "databases-and-storage": "Databases & storage", "message-queues": "Message queues", "internet-of-things": "Internet of things", "operating-systems": "Operating systems", "content-management-system": "Content management system", "web-analytics": "Web analytics"}
            dh_cfg = res.get("dockerhub") or {}
            cats = [{"name": cat_names.get(c, c), "slug": c} for c in (dh_cfg.get("categories") or [])]
            body = json.dumps({"description": dh_cfg.get("description"), "full_description": dh_cfg.get("overview"), "categories": cats}).encode()
            req2 = urllib.request.Request("https://hub.docker.com/v2/repositories/" + dh_user + "/" + res.get("name") + "/", data=body, headers={"Content-Type": "application/json", "Authorization": "JWT " + jwt}, method="PATCH")
            r2 = urllib.request.urlopen(req2, timeout=60)
            print("DH PATCH STATUS: " + str(r2.status))
            chk = json.loads(urllib.request.urlopen("https://hub.docker.com/v2/repositories/" + dh_user + "/" + res.get("name") + "/", timeout=60).read())
            print("DH VERIFY description: " + str(chk.get("description")))
            print("DH VERIFY categories: " + str([c.get("slug") for c in (chk.get("categories") or [])]))
            want_cats = list(dh_cfg.get("categories") or [])
            got_cats = [c.get("slug") for c in (chk.get("categories") or [])]
            if want_cats and set(want_cats) != set(got_cats):
                print("DH categories mismatch, fixing via web UI: want " + str(want_cats))
                rc = webcat.set_categories(dh_user, res.get("name"), want_cats)
                if rc != 0:
                    print("FAILED - DH categories web fix failed")
                    return rc
            print("DH VERIFY overview bytes: " + str(len((chk.get("full_description") or "").encode("utf-8"))))
        except urllib.error.HTTPError as e:
            print("DH FAILED " + str(e.code) + " " + e.read().decode()[:500])
            return 1
        except Exception as e:
            print("DH FAILED " + str(e)[:300])
            return 1
    print("DONE - manifest push OK")
    return 0

def main(argv=None):
    parser = argparse.ArgumentParser(prog="dhgh-mgr")
    sub = parser.add_subparsers(dest="command", required=True)
    p_list = sub.add_parser("list", help="list repos")
    p_list.add_argument("--source", "-s", default="all")
    p_list.add_argument("--tz", default="+8")
    p_list.add_argument("--account", "-a", default=None)
    p_list.add_argument("--label", default=None)
    p_list.add_argument("--search", default=None)
    p_fetch = sub.add_parser("fetch", help="fetch issues and comments + build report")
    p_fetch.add_argument("--source", "-s", default="all")
    p_fetch.add_argument("--month", "-m", default=None)
    p_fetch.add_argument("--year", "-y", default=None)
    p_fetch.add_argument("--tz", default="+8")
    p_fetch.add_argument("--repo", "-r", default=None)
    p_fetch.add_argument("--account", "-a", default=None)
    p_fetch.add_argument("--label", default=None)
    p_fetch.add_argument("--search", default=None)
    p_report = sub.add_parser("report", help="build MD report")
    p_report.add_argument("--source", "-s", default="all")
    p_report.add_argument("--month", "-m", default=None)
    p_report.add_argument("--year", "-y", default=None)
    p_report.add_argument("--tz", default="+8")
    p_report.add_argument("--repo", "-r", default=None)
    p_report.add_argument("--account", "-a", default=None)
    p_manifest = sub.add_parser("manifest", help="manifest build and push to GH and DH")
    m_sub = p_manifest.add_subparsers(dest="manifest_command", required=True)
    p_m_build = m_sub.add_parser("build", help="build frontpage.json from README via LLM")
    p_m_build.add_argument("--file", default="docs/frontpage.json")
    p_m_push = m_sub.add_parser("push", help="push manifest to GH and DH")
    p_m_push.add_argument("--source", "-s", default="all")
    p_m_push.add_argument("--file", default="docs/frontpage.json")
    p_m_push.add_argument("--dry-run", action="store_true")
    p_m_push.add_argument("--account", "-a", default=None)
    p_build = sub.add_parser("build", help="shortcut: --build manifest")
    p_build.add_argument("build_target", nargs="?", default="manifest")
    p_build.add_argument("--file", default="docs/frontpage.json")
    p_health = sub.add_parser("health", help="health check: config + token presence + API reachable")
    p_status = sub.add_parser("status", help="list or set group status planned / doing / done")
    st_sub = p_status.add_subparsers(dest="status_command", required=True)
    st_sub.add_parser("list", help="list all group status")
    p_st_set = st_sub.add_parser("set", help="set status for one group")
    p_st_set.add_argument("--repo", required=True)
    p_st_set.add_argument("--title", required=True)
    p_st_set.add_argument("--status", required=True)
    p_st_set.add_argument("--body", required=True)
    p_acc = sub.add_parser("account", help="manage accounts in config.yaml")
    acc_sub = p_acc.add_subparsers(dest="account_command", required=True)
    p_acc_list = acc_sub.add_parser("list", help="list accounts, token values hidden")
    p_acc_add = acc_sub.add_parser("add", help="add or update an account")
    p_acc_add.add_argument("--source", "-s", required=True, help="gh or dh")
    p_acc_add.add_argument("--name", required=True, help="account username")
    p_acc_add.add_argument("--token", default=None, help="token, or omit to be prompted without echo")
    p_acc_remove = acc_sub.add_parser("remove", help="remove an account")
    p_acc_remove.add_argument("--source", "-s", required=True, help="gh or dh")
    p_acc_remove.add_argument("--name", required=True, help="account username")
    p_upload = sub.add_parser("upload", help="upload self: git push code to GH + docker push image to DH")
    p_upload.add_argument("--source", "-s", default="all")
    p_upload.add_argument("--dry-run", action="store_true")
    p_upload.add_argument("--skip-git", action="store_true")
    p_upload.add_argument("--skip-docker", action="store_true")
    p_register = sub.add_parser("register", help="register new repo on GH and DH if missing")
    p_register.add_argument("--name", default=None, help="repo name, default git remote or folder name")
    p_register.add_argument("--source", "-s", default="all")
    p_register.add_argument("--dry-run", action="store_true")
    p_register.add_argument("--private", action="store_true")
    p_register.add_argument("--root", default=None, help="project folder, default cwd")
    p_delete = sub.add_parser("delete", help="delete repo on GH and DH, check only without --yes")
    p_delete.add_argument("--name", required=True, help="repo name, exact, no guessing")
    p_delete.add_argument("--source", "-s", default="all")
    p_delete.add_argument("--yes", action="store_true", help="really delete, cannot be undone")
    p_weblogin = sub.add_parser("web-login", help="DH web login via Playwright, save session for categories")
    p_weblogin.add_argument("--name", default=None, help="DH username, default config")
    p_cats = sub.add_parser("categories", help="set DH categories via web UI, API cannot")
    p_cats.add_argument("--repo", required=True, help="DH repo name")
    p_cats.add_argument("--set", required=True, help="comma slugs, max 3")
    args = parser.parse_args(argv)
    cfg = load_config()
    if args.command == "manifest":
        if args.manifest_command == "build":
            return cmd_manifest_build(args, cfg)
        if args.manifest_command == "push":
            return cmd_manifest_push(args, cfg)
    if args.command == "build":
        if getattr(args, "build_target", "manifest") == "manifest":
            return cmd_manifest_build(args, cfg)
        print("ERROR: only --build manifest is supported")
        return 1
    if args.command == "status":
        if args.status_command == "list":
            return cmd_status_list(args, cfg)
        if args.status_command == "set":
            return cmd_status_set(args, cfg)
        print("ERROR: status needs list or set")
        return 1
    if args.command == "health":
        return cmd_health(args, cfg)
    if args.command == "list":
        return cmd_list(args, cfg)
    if args.command == "fetch":
        return cmd_fetch(args, cfg)
    if args.command == "report":
        return cmd_fetch(args, cfg)
    if args.command == "upload":
        return upload_mod.cmd_upload(args, cfg, os.getcwd())
    if args.command == "register":
        return upload_mod.cmd_register(args, cfg, getattr(args, "root", None) or os.getcwd())
    if args.command == "delete":
        return upload_mod.cmd_delete(args, cfg, os.getcwd())
    if args.command == "web-login":
        return webcat.cmd_web_login(args, cfg)
    if args.command == "categories":
        return webcat.cmd_categories(args, cfg)
    if args.command == "account":
        if args.account_command == "list":
            return cmd_account_list(args, cfg)
        if args.account_command == "add":
            return cmd_account_add(args, cfg)
        if args.account_command == "remove":
            return cmd_account_remove(args, cfg)
    return 1

if __name__ == "__main__":
    sys.exit(main())
