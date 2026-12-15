# gh-dh-issues - GitHub client
# Code in English, chat in BM.

import requests

def gh_headers(token):
    return {
        "Authorization": "Bearer " + str(token),
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "gh-dh-issues-1.1.0",
    }

def list_repos(cfg):
    token = cfg["github"].get("token", "")
    user = cfg["user"]["github_username"]
    base = cfg["github"].get("api_base", "https://api.github.com")
    url = base + "/users/" + str(user) + "/repos"
    params = {"per_page": 100, "sort": "updated", "type": "all"}
    out = []
    page = 1
    while True:
        r = requests.get(url, headers=gh_headers(token), params={**params, "page": page}, timeout=30)
        if r.status_code != 200:
            return {"error": r.status_code, "body": r.text[:500], "repos": out}
        data = r.json()
        if not data:
            break
        out.extend(data)
        if len(data) < 100:
            break
        page += 1
        if len(out) >= int(cfg["github"].get("max_repo", 100)):
            break
    return {"error": None, "repos": out}

def list_issues(cfg, owner, repo):
    token = cfg["github"].get("token", "")
    base = cfg["github"].get("api_base", "https://api.github.com")
    url = base + "/repos/" + str(owner) + "/" + str(repo) + "/issues"
    params = {"per_page": 100, "state": "all", "sort": "created", "direction": "asc"}
    out = []
    page = 1
    while True:
        r = requests.get(url, headers=gh_headers(token), params={**params, "page": page}, timeout=30)
        if r.status_code != 200:
            return {"error": r.status_code, "body": r.text[:500], "issues": out}
        data = r.json()
        if not data:
            break
        # skip pull requests, keep issues only
        for item in data:
            if "pull_request" in item:
                continue
            out.append(item)
        if len(data) < 100:
            break
        page += 1
        if len(out) >= int(cfg["github"].get("max_issue_per_repo", 100)):
            break
    return {"error": None, "issues": out}

def list_issue_comments(cfg, owner, repo, number):
    # BUG-03 fix GH: paginate all pages, was ONE page only, comments above 100 were cut silently.
    token = cfg["github"].get("token", "")
    base = cfg["github"].get("api_base", "https://api.github.com")
    url = base + "/repos/" + str(owner) + "/" + str(repo) + "/issues/" + str(number) + "/comments"
    out = []
    page = 1
    while True:
        r = requests.get(url, headers=gh_headers(token), params={"per_page": 100, "page": page}, timeout=30)
        if r.status_code != 200:
            return out
        data = r.json()
        if not data:
            break
        out.extend(data)
        if len(data) < 100:
            break
        page += 1
    return out
