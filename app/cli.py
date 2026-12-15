# gh-dh-issues - CLI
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

from app import gh_client, dh_client
from app.report import build_report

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

def config_path():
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
    print("gh-dh-issues 1.0.0 - ACCOUNT LIST")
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
    print("gh-dh-issues 1.0.0 - ACCOUNT ADD")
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
    print("gh-dh-issues 1.0.0 - ACCOUNT REMOVE")
    print("Removed account: " + name + " source=" + ("GH" if kind == "github" else "DH"))
    print("DONE - account remove OK")
    return 0


def cmd_health(args, cfg):
    # Health check: config + token presence + output writable + GH/DH API reachable.
    # Never prints token values. Shows length only.
    print("gh-dh-issues 1.0.0 - HEALTH")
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
                break
        except Exception as e:
            print("FAIL - " + label + " API exception=" + str(e)[:100])
            ok = False
    print("STATUS: " + ("HEALTHY" if ok else "UNHEALTHY"))
    print("DONE - health OK" if ok else "DONE - health FAIL")
    return 0 if ok else 1

def cmd_list(args, cfg):
    src = norm_source(args.source)
    tz_offset = parse_tz(getattr(args, "tz", "+8"))
    account_filter = getattr(args, "account", None)
    print("gh-dh-issues 1.0.0 - LIST")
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
                print("GH repos: " + str(len(res["repos"])))
                for r in res["repos"]:
                    print("- " + str(r.get("full_name")) + " | updated: " + convert_dt(str(r.get("updated_at")), tz_offset) + " | private: " + str(r.get("private")))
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
                print("DH repos: " + str(len(res["repos"])))
                for r in res["repos"]:
                    print("- " + str(r.get("namespace")) + "/" + str(r.get("name")) + " | star: " + str(r.get("star_count")) + " | pull: " + str(r.get("pull_count")) + " | updated: " + convert_dt(str(r.get("last_updated")), tz_offset))
    print("DONE - list OK")
    return 0

def collect_all(cfg, source="all", month=None, year=None, tz_offset=8, repo_filter=None, account_filter=None):
    src = norm_source(source)
    items = []
    if src in ("GH", "all") and cfg["github"].get("enabled"):
        for acc in get_accounts(cfg, "github"):
            if account_filter and str(acc["name"]).lower() != str(account_filter).lower():
                continue
            c2 = sub_cfg(cfg, "github", acc)
            repos = gh_client.list_repos(c2)
            if repos.get("error"):
                continue
            for repo in repos["repos"]:
                if repo_filter and str(repo.get("name", "")).lower() != str(repo_filter).lower() and str(repo.get("full_name", "")).lower() != str(repo_filter).lower():
                    continue
                owner = repo.get("owner", {}).get("login") or acc["name"]
                name = repo.get("name")
                iss = gh_client.list_issues(c2, owner, name)
                if iss.get("error"):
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
                continue
            for repo in repos["repos"]:
                if repo_filter and str(repo.get("name", "")).lower() != str(repo_filter).lower() and (str(repo.get("namespace", "")) + "/" + str(repo.get("name", ""))).lower() != str(repo_filter).lower():
                    continue
                ns = repo.get("namespace") or acc["name"]
                name = repo.get("name")
                full = str(ns) + "/" + str(name)
                cres = dh_client.list_repo_comments(c2, ns, name)
                comments = cres.get("comments", []) if not cres.get("error") else []
                for c in comments:
                    raw = str(c.get("created_at", ""))
                    if not match_date(raw, month, year):
                        continue
                    items.append({"source": "DH", "account": acc["name"], "repo": full, "datetime": convert_dt(raw, tz_offset), "author": str(c.get("user", "")), "title": "DH comment on " + full, "body": str(c.get("comment", "") or ""), "url": "", "kind": "dh-comment"})
                if match_date(str(repo.get("last_updated", "")), month, year):
                    items.append({"source": "DH", "account": acc["name"], "repo": full, "datetime": convert_dt(str(repo.get("last_updated", "")), tz_offset), "author": str(ns), "title": "DH repo " + full + " star=" + str(repo.get("star_count")) + " pull=" + str(repo.get("pull_count")), "body": str(repo.get("description", "") or ""), "url": "https://hub.docker.com/r/" + full, "kind": "dh-repo-info"})
    return items

def cmd_fetch(args, cfg):
    src = norm_source(getattr(args, "source", "all"))
    month = getattr(args, "month", None)
    year = getattr(args, "year", None)
    tz_offset = parse_tz(getattr(args, "tz", "+8"))
    repo_filter = getattr(args, "repo", None)
    account_filter = getattr(args, "account", None)
    print("gh-dh-issues 1.0.0 - FETCH source=" + src + " month=" + str(month or "") + " year=" + str(year or "") + " repo=" + str(repo_filter or "") + " tz=UTC" + ("+" if tz_offset >= 0 else "") + str(tz_offset))
    items = collect_all(cfg, source=src, month=month, year=year, tz_offset=tz_offset, repo_filter=repo_filter, account_filter=account_filter)
    print("Total quoted items: " + str(len(items)))
    fpath = build_report(cfg, items)
    print("Report ready: " + fpath)
    return 0

def main(argv=None):
    parser = argparse.ArgumentParser(prog="gh-dh-issues")
    sub = parser.add_subparsers(dest="command", required=True)
    p_list = sub.add_parser("list", help="list repos")
    p_list.add_argument("--source", "-s", default="all")
    p_list.add_argument("--tz", default="+8")
    p_list.add_argument("--account", "-a", default=None)
    p_fetch = sub.add_parser("fetch", help="fetch issues and comments + build report")
    p_fetch.add_argument("--all", action="store_true")
    p_fetch.add_argument("--source", "-s", default="all")
    p_fetch.add_argument("--month", "-m", default=None)
    p_fetch.add_argument("--year", "-y", default=None)
    p_fetch.add_argument("--tz", default="+8")
    p_fetch.add_argument("--repo", "-r", default=None)
    p_fetch.add_argument("--account", "-a", default=None)
    p_report = sub.add_parser("report", help="build MD report")
    p_report.add_argument("--format", default="md")
    p_report.add_argument("--source", "-s", default="all")
    p_report.add_argument("--month", "-m", default=None)
    p_report.add_argument("--year", "-y", default=None)
    p_report.add_argument("--tz", default="+8")
    p_report.add_argument("--repo", "-r", default=None)
    p_report.add_argument("--account", "-a", default=None)
    p_health = sub.add_parser("health", help="health check: config + token presence + API reachable")
    p_status = sub.add_parser("status", help="alias for health")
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
    args = parser.parse_args(argv)
    cfg = load_config()
    if args.command in ("health", "status"):
        return cmd_health(args, cfg)
    if args.command == "list":
        return cmd_list(args, cfg)
    if args.command == "fetch":
        return cmd_fetch(args, cfg)
    if args.command == "report":
        return cmd_fetch(args, cfg)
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
