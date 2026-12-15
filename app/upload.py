# dhgh-mgr - upload self to GH + DH
# Code in English, chat in BM.
# Upload runs on HOST, not inside Docker. Host has git + docker.
# It pushes code to GH and image to DH. It never prints tokens.
# It does NOT build image. Build first with ./scripts/dev.sh install.
# It does NOT push frontpage. Frontpage is manifest push, separate command.

import subprocess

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
    print("dhgh-mgr 1.1.0 - UPLOAD source=" + src + " dry_run=" + str(dry))
    print("GH repo: " + gh_user + "/" + repo)
    print("DH image: " + dh_user + "/" + repo + ":1.1.0 + :latest")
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
        img_ver = dh_user + "/" + repo + ":1.1.0"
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
            print("FAILED - DH push 1.1.0 failed")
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
