# dhgh-mgr - Docker Hub client
# Code in English, chat in BM.
# Nota: DH tiada Issues. Yang ada cuma repo list, repo detail, dan komen repo.
# Nota DH auth: PAT tidak boleh guna terus sebagai Bearer.
# Kena POST /v2/users/login/ dengan username + PAT sebagai password, dapat JWT, lepas tu guna JWT sebagai Bearer.

import requests

_CACHED_TOKENS = {}

def get_bearer_token(cfg):
    # BUG-02 fix: JWT cache is a dict keyed by username, not one global token.
    # Was: one _CACHED_TOKEN for all accounts, 2nd account got 1st account JWT.
    base = cfg["dockerhub"].get("api_base", "https://hub.docker.com/v2")
    user = cfg["user"]["dockerhub_username"]
    key = str(user or "").strip().lower()
    if key in _CACHED_TOKENS:
        return _CACHED_TOKENS[key]
    pat = str(cfg["dockerhub"].get("token", ""))
    if not pat or "ISI_TOKEN" in pat:
        return ""
    r = requests.post(base + "/users/login/", json={"username": user, "password": pat}, timeout=30)
    if r.status_code != 200:
        return ""
    tok = r.json().get("token", "")
    if tok:
        _CACHED_TOKENS[key] = tok
    return tok

def dh_headers(cfg):
    tok = get_bearer_token(cfg)
    h = {"User-Agent": "dhgh-mgr-1.1.1"}
    if tok:
        h["Authorization"] = "Bearer " + tok
    return h

def list_repos(cfg):
    user = cfg["user"]["dockerhub_username"]
    base = cfg["dockerhub"].get("api_base", "https://hub.docker.com/v2")
    url = base + "/repositories/" + str(user) + "/"
    out = []
    next_url = url
    while next_url:
        r = requests.get(next_url, headers=dh_headers(cfg), params={"page_size": 100}, timeout=30)
        if r.status_code != 200:
            return {"error": r.status_code, "body": r.text[:500], "repos": out}
        data = r.json()
        out.extend(data.get("results", []))
        next_url = data.get("next")
        if len(out) >= int(cfg["dockerhub"].get("max_repo", 100)):
            break
    return {"error": None, "repos": out}

def list_repo_comments(cfg, owner, repo):
    # BUG-03 fix DH: follow next_url all pages, was ONE page only, comments above 100 were cut silently.
    base = cfg["dockerhub"].get("api_base", "https://hub.docker.com/v2")
    url = base + "/repositories/" + str(owner) + "/" + str(repo) + "/comments/"
    out = []
    next_url = url
    while next_url:
        r = requests.get(next_url, headers=dh_headers(cfg), params={"page_size": 100}, timeout=30)
        if r.status_code == 404:
            # DH removed repo comments: endpoint returns 404 HTML for every repo.
            # That is "no comments available", not a failure.
            return {"error": None, "comments": out, "note": "DH comments endpoint removed (404)"}
        if r.status_code != 200:
            body = r.text[:500] if r.text[:1] in ("{", "[") else "non-JSON body, " + str(len(r.text)) + " bytes"
            return {"error": r.status_code, "body": body, "comments": out}
        data = r.json()
        out.extend(data.get("results", []))
        next_url = data.get("next")
    return {"error": None, "comments": out}
