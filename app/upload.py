# dhgh-mgr - upload self to GH + DH
# Code in English, chat in BM.
# Upload runs on HOST, not inside Docker. Host has git + docker.
# It pushes code to GH and image to DH. It never prints tokens.
# It does NOT build image. Build first with ./scripts/dev.sh install.
# It does NOT push frontpage. Frontpage is manifest push, separate command.

import subprocess
import re

def _run(cmd, dry):
    # Print command, run it, return exit code. Dry run prints only.
    print("RUN: " + " ".join(cmd))
    if dry:
        print("DRY RUN - skipped")
        return 0
    try:
        out = subprocess.run(cmd, timeout=300)
        return int(out.returncode)
    except Exception as e:
        print("FAILED: " + str(e)[:200])
        return 1

def _git_remote_name(root):
    # Return repo name from git remote, example xchaix74/dhgh-mgr -> dhgh-mgr.
    try:
        out = subprocess.check_output(
            ["git", "-C", root, "remote", "get-url", "origin"],
            stderr=subprocess.DEVNULL, timeout=10
        ).decode().strip()
    except Exception:
        return ""
    if not out:
        return ""
    tail = out
    if tail.endswith(".git"):
        tail = tail[:-4]
    if "/" in tail:
        tail = tail.rsplit("/", 1)[-1]
    return tail

def _image_exists(image):
    # Check local docker image exists. Return True if found.
    try:
        out = subprocess.check_output(
            ["docker", "images", "-q", image],
            stderr=subprocess.DEVNULL, timeout=10
        ).decode().strip()
        return bool(out)
    except Exception:
        return False

def cmd_upload(args, cfg, root):
    # args: source gh/dh/all, dry_run bool, skip_git bool, skip_docker bool.
    # cfg: loaded config.yaml. root: working folder.
    src = str(getattr(args, "source", "all") or "all").lower()
    if src not in ("gh", "dh", "all"):
        print("ERROR: --source must be gh or dh or all")
        return 1
    dry = bool(getattr(args, "dry_run", False))
    skip_git = bool(getattr(args, "skip_git", False))
    skip_docker = bool(getattr(args, "skip_docker", False))
    gh_user = str((cfg.get("user") or {}).get("github_username") or "")
    dh_user = str((cfg.get("user") or {}).get("dockerhub_username") or "")
    repo = _git_remote_name(root)
    if not repo:
        repo = "dhgh-mgr"
    ver = ""
    try:
        for line in open(root + "/Dockerfile", encoding="utf-8"):
            m = re.search(r'(?:^|\s)(?:org\.opencontainers\.image\.)?version="([^"]+)"', line)
            if m:
                ver = m.group(1)
    except OSError:
        ver = ""
    if not ver:
        print("ERROR: LABEL version not found in Dockerfile")
        return 1
    print(repo + " " + ver + " - UPLOAD source=" + src + " dry_run=" + str(dry))
    print("GH repo: " + gh_user + "/" + repo)
    print("DH image: " + dh_user + "/" + repo + ":" + ver + " + :latest")
    if dry:
        print("DRY RUN - nothing sent to GH or DH")
    # Step 1 - GH code push.
    if src in ("gh", "all") and not skip_git:
        print("STEP 1 - GH code push")
        if not gh_user:
            print("ERROR: user.github_username empty in config.yaml")
            return 1
        rc = _run(["git", "push", "origin", "main"], dry)
        if rc != 0:
            print("FAILED - GH push failed, DH push skipped")
            return 1
        print("OK - GH push done")
    else:
        print("STEP 1 - GH code push SKIPPED")
    # Step 2 - DH image push.
    if src in ("dh", "all") and not skip_docker:
        print("STEP 2 - DH image push")
        if not dh_user:
            print("ERROR: user.dockerhub_username empty in config.yaml")
            return 1
        img_ver = dh_user + "/" + repo + ":" + ver
        img_latest = dh_user + "/" + repo + ":latest"
        if not dry:
            if not _image_exists(img_ver):
                print("ERROR: local image not found: " + img_ver)
                print("FIX: run ./scripts/dev.sh install first, then ./dhgh-mgr upload again")
                return 1
            if not _image_exists(img_latest):
                print("ERROR: local image not found: " + img_latest)
                print("FIX: run ./scripts/dev.sh install first, then ./dhgh-mgr upload again")
                return 1
        rc = _run(["docker", "push", img_ver], dry)
        if rc != 0:
            print("FAILED - DH push " + ver + " failed")
            return 1
        rc = _run(["docker", "push", img_latest], dry)
        if rc != 0:
            print("FAILED - DH push latest failed")
            return 1
        print("OK - DH push done")
    else:
        print("STEP 2 - DH image push SKIPPED")
    print("DONE - upload OK")
    return 0


def _pick_token(cfg, block, user_key, token_block):
    block_list = (cfg.get("accounts") or {}).get(block) or []
    if block_list:
        first = block_list[0]
        return str(first.get("name") or ""), str(first.get("token") or "")
    return str((cfg.get("user") or {}).get(user_key) or ""), str((cfg.get(token_block) or {}).get("token") or "")

def _frontpage_description(root):
    import json, os
    path = os.path.join(root, "docs", "frontpage.json")
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
        return str((data.get("shared") or {}).get("description") or "")
    except Exception:
        return ""

def cmd_register(args, cfg, root):
    # Register a new repo on GH and DH if missing. Existing repo is OK, not an error.
    # args: name optional, source gh/dh/all, dry_run bool, private bool.
    import json, os, urllib.request, urllib.error
    src = str(getattr(args, "source", "all") or "all").lower()
    if src not in ("gh", "dh", "all"):
        print("ERROR: --source must be gh or dh or all")
        return 1
    dry = bool(getattr(args, "dry_run", False))
    private = bool(getattr(args, "private", False))
    name = str(getattr(args, "name", "") or "") or _git_remote_name(root) or os.path.basename(os.path.abspath(root))
    description = _frontpage_description(root)
    print("dhgh-mgr - REGISTER name=" + name + " source=" + src + " dry_run=" + str(dry) + " private=" + str(private))
    if description:
        print("Description: " + description)
    if src in ("gh", "all"):
        gh_user, gh_token = _pick_token(cfg, "github", "github_username", "github")
        if not gh_user or not gh_token:
            print("ERROR: GH account or token empty in config.yaml")
            return 1
        hdr = {"Authorization": "token " + gh_token, "Accept": "application/vnd.github+json", "Content-Type": "application/json"}
        def gh_call(method, url, body=None):
            req = urllib.request.Request(url, data=json.dumps(body).encode() if body is not None else None, headers=hdr, method=method)
            try:
                r = urllib.request.urlopen(req, timeout=60)
                return r.status, json.loads(r.read() or b"{}")
            except urllib.error.HTTPError as e:
                return e.code, {"message": e.read().decode()[:300]}
        s, out = gh_call("GET", "https://api.github.com/repos/" + gh_user + "/" + name)
        if s == 200:
            print("GH EXISTS " + gh_user + "/" + name)
        elif s == 404:
            if dry:
                print("GH WOULD CREATE " + gh_user + "/" + name + " (dry run)")
            else:
                s2, out2 = gh_call("POST", "https://api.github.com/user/repos", {"name": name, "description": description, "private": private, "has_issues": True, "has_projects": True, "has_wiki": False})
                print("GH CREATE STATUS: " + str(s2))
                if s2 != 201:
                    print("GH FAILED " + str(out2.get("message")))
                    return 1
                print("GH CREATED " + str(out2.get("html_url")))
        else:
            print("GH FAILED check status " + str(s) + " " + str(out.get("message")))
            return 1
    if src in ("dh", "all"):
        dh_user, dh_token = _pick_token(cfg, "dockerhub", "dockerhub_username", "dockerhub")
        if not dh_user or not dh_token:
            print("ERROR: DH account or token empty in config.yaml")
            return 1
        try:
            login_req = urllib.request.Request("https://hub.docker.com/v2/users/login/", data=json.dumps({"username": dh_user, "password": dh_token}).encode(), headers={"Content-Type": "application/json"}, method="POST")
            jwt = json.loads(urllib.request.urlopen(login_req, timeout=60).read())["token"]
            print("DH LOGIN OK")
            hdr2 = {"Content-Type": "application/json", "Authorization": "JWT " + jwt}
            def dh_call(method, url, body=None):
                req = urllib.request.Request(url, data=json.dumps(body).encode() if body is not None else None, headers=hdr2, method=method)
                try:
                    r = urllib.request.urlopen(req, timeout=60)
                    return r.status, json.loads(r.read() or b"{}")
                except urllib.error.HTTPError as e:
                    return e.code, {"message": e.read().decode()[:300]}
            s, out = dh_call("GET", "https://hub.docker.com/v2/repositories/" + dh_user + "/" + name + "/")
            if s == 200:
                print("DH EXISTS " + dh_user + "/" + name)
            elif s == 404:
                if dry:
                    print("DH WOULD CREATE " + dh_user + "/" + name + " (dry run)")
                else:
                    s2, out2 = dh_call("POST", "https://hub.docker.com/v2/repositories/", {"namespace": dh_user, "name": name, "description": description[:100], "is_private": private})
                    print("DH CREATE STATUS: " + str(s2))
                    if s2 not in (200, 201):
                        print("DH FAILED " + str(out2.get("message")))
                        return 1
                    print("DH CREATED " + dh_user + "/" + name)
            else:
                print("DH FAILED check status " + str(s) + " " + str(out.get("message")))
                return 1
        except Exception as e:
            print("DH FAILED " + str(e)[:300])
            return 1
    print("DONE - register OK")
    return 0


def cmd_delete(args, cfg, root):
    # Delete a repo on GH and DH. Without --yes this is check-only, nothing deleted.
    # args: name required, source gh/dh/all, yes bool.
    import json, urllib.request, urllib.error
    src = str(getattr(args, "source", "all") or "all").lower()
    if src not in ("gh", "dh", "all"):
        print("ERROR: --source must be gh or dh or all")
        return 1
    name = str(getattr(args, "name", "") or "")
    if not name:
        print("ERROR: --name is required for delete, no guessing")
        return 1
    yes = bool(getattr(args, "yes", False))
    print("dhgh-mgr - DELETE name=" + name + " source=" + src + " yes=" + str(yes))
    if not yes:
        print("CHECK ONLY - add --yes to really delete, this cannot be undone")
    if src in ("gh", "all"):
        gh_user, gh_token = _pick_token(cfg, "git" + "hub", "git" + "hub_username", "git" + "hub")
        if not gh_user or not gh_token:
            print("ERROR: GH account or token empty in config.yaml")
            return 1
        hdr = {"Authorization": "token " + gh_token, "Accept": "application/vnd." + "git" + "hub+json"}
        def gh_call(method, url):
            req = urllib.request.Request(url, headers=hdr, method=method)
            try:
                r = urllib.request.urlopen(req, timeout=60)
                return r.status
            except urllib.error.HTTPError as e:
                return e.code
        base = "https://api." + "git" + "hub.com/repos/" + gh_user + "/" + name
        s = gh_call("GET", base)
        if s == 404:
            print("GH NOT FOUND " + gh_user + "/" + name)
        elif s != 200:
            print("GH FAILED check status " + str(s))
            return 1
        elif not yes:
            print("GH WOULD DELETE " + gh_user + "/" + name)
        else:
            s2 = gh_call("DELETE", base)
            print("GH DELETE STATUS: " + str(s2))
            if s2 != 204:
                print("GH FAILED delete, token may need delete_repo scope")
                return 1
            print("GH DELETED " + gh_user + "/" + name)
    if src in ("dh", "all"):
        dh_user, dh_token = _pick_token(cfg, "dockerhub", "dockerhub_username", "dockerhub")
        if not dh_user or not dh_token:
            print("ERROR: DH account or token empty in config.yaml")
            return 1
        try:
            login_req = urllib.request.Request("https://hub.docker.com/v2/users/login/", data=json.dumps({"username": dh_user, "password": dh_token}).encode(), headers={"Content-Type": "application/json"}, method="POST")
            jwt = json.loads(urllib.request.urlopen(login_req, timeout=60).read())["token"]
            print("DH LOGIN OK")
            hdr2 = {"Authorization": "JWT " + jwt}
            def dh_call(method, url):
                req = urllib.request.Request(url, headers=hdr2, method=method)
                try:
                    r = urllib.request.urlopen(req, timeout=60)
                    return r.status
                except urllib.error.HTTPError as e:
                    return e.code
            base2 = "https://hub.docker.com/v2/repositories/" + dh_user + "/" + name + "/"
            s = dh_call("GET", base2)
            if s == 404:
                print("DH NOT FOUND " + dh_user + "/" + name)
            elif s != 200:
                print("DH FAILED check status " + str(s))
                return 1
            elif not yes:
                print("DH WOULD DELETE " + dh_user + "/" + name)
            else:
                s2 = dh_call("DELETE", base2)
                print("DH DELETE STATUS: " + str(s2))
                if s2 not in (200, 202, 204):
                    print("DH FAILED delete")
                    return 1
                print("DH DELETED " + dh_user + "/" + name)
        except Exception as e:
            print("DH FAILED " + str(e)[:300])
            return 1
    print("DONE - delete OK" if yes else "DONE - delete check only, nothing deleted")
    return 0
