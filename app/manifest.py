# gh-dh-issues - manifest build and push
# Code in English, chat in BM.
# Build reads README.md + config.yaml usernames only + git remote + Dockerfile.
# Push reads frontpage.json shared block only. No token is ever written to manifest.
# Rules live in code, not in manifest: DH description max 100 bytes, GH description max 350 chars,
# GH topics max 20, overview max 25000 bytes. DH category is manual in DH web, API cannot set it.

import json
import os
import subprocess
import urllib.request
import urllib.error

import yaml

DH_DESC_MAX_BYTES = 100
GH_DESC_MAX_CHARS = 350
GH_TOPICS_MAX = 20
OVERVIEW_MAX_BYTES = 25000

def _read_text(path):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return f.read()
    except Exception:
        return ""

def _run_git_remote(root):
    try:
        out = subprocess.check_output(
            ["git", "-C", root, "remote", "get-url", "origin"],
            stderr=subprocess.DEVNULL, timeout=10
        ).decode().strip()
        return out
    except Exception:
        return ""

def _parse_github_remote(url):
    u = (url or "").strip()
    if u.endswith(".git"):
        u = u[:-4]
    if "github.com" not in u:
        return "", ""
    tail = u.split("github.com", 1)[1].lstrip(":/")
    parts = tail.split("/")
    if len(parts) < 2:
        return "", ""
    return parts[0], parts[1]
    repo = m.group(2)
    if repo.endswith(".git"):
        repo = repo[:-4]
    return m.group(1), repo

def load_manifest(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)

def resolve_manifest(data, root):
    # Resolve *_from pointers to shared values. Returns plain dict for GH and DH.
    shared = data.get("shared") or {}
    overview_text = ""
    overview_file = shared.get("overview_file") or "README.md"
    if overview_file:
        overview_text = _read_text(os.path.join(root, overview_file))
    out = {
        "name": shared.get("name") or "",
        "description": shared.get("description") or "",
        "homepage": shared.get("homepage") or "",
        "topics": list(shared.get("topics") or []),
        "overview": overview_text,
        "github": dict(data.get("github") or {}),
        "dockerhub": dict(data.get("dockerhub") or {}),
    }
    return out

# OVERVIEW 1-TO-1 RULE:
# If README fits DH max 25000 bytes, use README exactly, no LLM.
# Only if README is too long, ask LLM to summarise it into overview.
def overview_for_push(resolved):
    ov = resolved.get("overview") or ""
    if len(ov.encode("utf-8")) <= OVERVIEW_MAX_BYTES:
        return ov, "1-to-1 README"
    # Too long - LLM must summarise, caller will handle via ask_llm if needed
    return ov[:OVERVIEW_MAX_BYTES], "truncated to 25000, LLM summary needed"

def validate_manifest(resolved):
    errors = []
    desc = resolved.get("description") or ""
    if len(desc.encode("utf-8")) > DH_DESC_MAX_BYTES:
        errors.append("description is " + str(len(desc.encode("utf-8"))) + " bytes, DH max is " + str(DH_DESC_MAX_BYTES))
    if len(desc) > GH_DESC_MAX_CHARS:
        errors.append("description is " + str(len(desc)) + " chars, GH max is " + str(GH_DESC_MAX_CHARS))
    topics = resolved.get("topics") or []
    if len(topics) > GH_TOPICS_MAX:
        errors.append("topics count is " + str(len(topics)) + ", GH max is " + str(GH_TOPICS_MAX))
    overview = resolved.get("overview") or ""
    if len(overview.encode("utf-8")) > OVERVIEW_MAX_BYTES:
        errors.append("overview is " + str(len(overview.encode("utf-8"))) + " bytes, max is " + str(OVERVIEW_MAX_BYTES))
    if not resolved.get("name"):
        errors.append("shared.name is empty")
    if not overview:
        errors.append("overview is empty, check shared.overview_file")
    return errors

# --- GATE CHECKPOINT 1 + LLM (OpenAI-standard) ---
class LlmBlocked(Exception):
    pass

def check_llm_gate(cfg):
    # CHECKPOINT 1 - block early if no OpenAI-standard LLM.
    # Returns (base_url, model, timeout, max_retries, temperature).
    # Raises LlmBlocked with manual instructions if gate fails.
    llm = (cfg or {}).get("llm") or {}
    if not llm.get("enabled", True):
        raise LlmBlocked("LLM is disabled in config.yaml llm.enabled=false. Write manifest manually using docs/frontpage.sample.json, then run manifest push.")
    base = str(llm.get("base_url") or "http://localhost:11434/v1").rstrip("/")
    model = str(llm.get("model") or "")
    timeout = int(llm.get("timeout_seconds") or 120)
    retries = int(llm.get("max_retries") or 3)
    temp = float(llm.get("temperature") if llm.get("temperature") is not None else 0.2)
    if not model:
        raise LlmBlocked("No llm.model in config.yaml. Set llm.model, or write manifest manually using docs/frontpage.sample.json.")
    # Must speak OpenAI standard: GET {base}/models must return JSON with data list.
    try:
        req = urllib.request.Request(base + "/models", headers={"Content-Type": "application/json"}, method="GET")
        out = json.loads(urllib.request.urlopen(req, timeout=10).read())
        names = [str(m.get("id", "")) for m in out.get("data", [])]
        if not names:
            raise ValueError("empty models list")
        if model not in names:
            # Model not present - ask user to pull it, do not silently switch.
            raise LlmBlocked("Model " + model + " not found on LLM server. Run: ollama pull " + model + " - or change llm.model in config.yaml - or write manifest manually using docs/frontpage.sample.json.")
        return (base, model, timeout, retries, temp)
    except LlmBlocked:
        raise
    except Exception as e:
        raise LlmBlocked("No OpenAI-standard LLM at " + base + " - error: " + str(e)[:200] + ". Check Ollama is running, or write manifest manually using docs/frontpage.sample.json, then run manifest push.")

def ask_llm(base, model, timeout, temp, readme, attempt, last_error, last_desc=""):
    # Ask LLM via OpenAI-standard /chat/completions. Return parsed dict or raise.
    # Target 80 bytes, not 100, so there is margin. Do NOT copy README sentence.
    prompt = (
        "You are a helper that writes a short project description.\n"
        "Write a NEW short sentence, do NOT copy the README sentence.\n"
        "Return ONLY valid JSON, no other text.\n"
        "Schema: {\"description\": \"one sentence\", \"topics\": [\"6 short lowercase tags\"]}\n"
        "Rules: description must be 80 bytes or less, aim for 60 to 80 bytes. Count every letter and space.\n"
        "Good example that passes: \"CLI that collects GH + Docker Hub feedback into one report.\" (60 bytes)\n"
        "Bad example that fails: \"Docker + Python CLI that collects GH and Docker Hub user feedback into one numbered report for an AI team.\" (106 bytes, too long, do NOT use this)\n"
        "Topics must be 6 items, lowercase, no spaces.\n"
    )
    # Special prompt for Malaysian model - do not expand abbreviations
    if "malaysian" in str(model).lower() or "supa-ai" in str(model).lower():
        prompt += " Do not expand abbreviations. Use CLI, GH, DH directly. Short, max 90 bytes, 1 sentence only. No extra adjectives like powerful."
    if last_error:
        prompt += "Previous attempt failed: " + str(last_error) + ".\n"
    if last_desc:
        prompt += "Previous description was too long: \"" + str(last_desc) + "\". Write a SHORTER new sentence, remove words, keep only the core idea.\n"
    prompt += "README (for meaning only, do NOT copy its first sentence):\n" + (readme or "")[:4000]
    body = json.dumps({
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": temp,
        "stream": False,
    }).encode()
    req = urllib.request.Request(base + "/chat/completions", data=body, headers={"Content-Type": "application/json"}, method="POST")
    out = json.loads(urllib.request.urlopen(req, timeout=timeout).read())
    txt = str((out.get("choices") or [{}])[0].get("message", {}).get("content", "") or "").strip()
    start = txt.find("{")
    end = txt.rfind("}") + 1
    if start < 0 or end <= 0:
        raise ValueError("LLM did not return JSON")
    raw = txt[start:end]
    # Model kecil selalu letak newline sebenar dalam string JSON - bersihkan dulu
    try:
        return json.loads(raw, strict=False)
    except Exception:
        # Cuba lagi: buang newline / tab dalam string
        cleaned = raw.replace("\n", " ").replace("\r", " ").replace("\t", " ")
        return json.loads(cleaned, strict=False)

def build_manifest_with_llm(root, output_path, cfg):
    # Full flow with gate + retry loop. Raises LlmBlocked on gate fail.
    base, model, timeout, retries, temp = check_llm_gate(cfg)
    readme = _read_text(os.path.join(root, "README.md"))
    cfg_raw = {}
    try:
        cfg_raw = yaml.safe_load(_read_text(os.path.join(root, "config.yaml"))) or {}
    except Exception:
        cfg_raw = {}
    gh_user = str((cfg_raw.get("user") or {}).get("github_username") or "")
    dh_user = str((cfg_raw.get("user") or {}).get("dockerhub_username") or "")
    remote = _run_git_remote(root)
    gh_owner, repo = _parse_github_remote(remote)
    if not repo:
        repo = "gh-dh-issues"
    if not dh_user:
        dh_user = gh_user
    homepage = "https://hub.docker.com/r/" + dh_user + "/" + repo if dh_user else ""
    last_error = ""
    last_desc = ""
    llm_data = None
    for attempt in range(1, retries + 1):
        try:
            cand = ask_llm(base, model, timeout, temp, readme, attempt, last_error, last_desc)
            desc = str(cand.get("description") or "").strip()
            topics = cand.get("topics") or []
            if not desc:
                raise ValueError("description is empty")
            if len(desc.encode("utf-8")) > DH_DESC_MAX_BYTES:
                last_desc = desc
                raise ValueError("description is " + str(len(desc.encode("utf-8"))) + " bytes, max 100, shorten by " + str(len(desc.encode("utf-8")) - 80) + " bytes")
            if len(topics) != 6:
                raise ValueError("topics must be 6 items")
            llm_data = {"description": desc, "topics": [str(x).lower().strip().replace(" ", "-") for x in topics]}
            break
        except Exception as e:
            last_error = str(e)[:300]
            print("LLM ATTEMPT " + str(attempt) + "/" + str(retries) + " FAILED: " + last_error)
            if attempt >= retries:
                raise LlmBlocked("LLM failed after " + str(retries) + " tries. Write manifest manually using docs/frontpage.sample.json, then run manifest push.")
    release_llm(base, model)
    data = {
        "project": repo,
        "shared": {
            "name": repo,
            "description": llm_data["description"],
            "homepage": homepage,
            "overview_file": "README.md",
            "topics": llm_data["topics"],
            "license": "GFGF-2GF",
        },
        "github": {
            "description_from": "shared.description",
            "homepage_from": "shared.homepage",
            "topics_from": "shared.topics",
            "has_issues": True,
            "has_projects": True,
            "has_wiki": False,
            "has_discussions": False,
            "has_downloads": True,
        },
        "dockerhub": {
            "description_from": "shared.description",
            "overview_from": "shared.overview_file",
        },
    }
    os.makedirs(os.path.dirname(os.path.abspath(output_path)) or ".", exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
        f.write("\n")
    return data

def build_manifest_multi(root, output_path, cfg):
    # Try several LLM candidates, pick the wisest one. No regex fallback.
    llm = (cfg or {}).get("llm") or {}
    base = str(llm.get("base_url") or "http://localhost:11434/v1").rstrip("/")
    timeout = int(llm.get("timeout_seconds") or 120)
    temp = float(llm.get("temperature") if llm.get("temperature") is not None else 0.2)
    candidates = llm.get("candidates") or [llm.get("model") or "qwen2.5:7b"]
    readme = _read_text(os.path.join(root, "README.md"))
    cfg_raw = {}
    try:
        cfg_raw = yaml.safe_load(_read_text(os.path.join(root, "config.yaml"))) or {}
    except Exception:
        cfg_raw = {}
    dh_user = str((cfg_raw.get("user") or {}).get("dockerhub_username") or "")
    remote = _run_git_remote(root)
    _, repo = _parse_github_remote(remote)
    if not repo:
        repo = "gh-dh-issues"
    homepage = "https://hub.docker.com/r/" + dh_user + "/" + repo if dh_user else ""
    results = []
    for model in candidates:
        # Check model exists first, skip if not pulled, do not block whole run
        try:
            req = urllib.request.Request(base + "/models", headers={"Content-Type": "application/json"}, method="GET")
            out = json.loads(urllib.request.urlopen(req, timeout=10).read())
            names = [str(m.get("id", "")) for m in out.get("data", [])]
            if model not in names:
                print("CANDIDATE SKIP - " + model + " not pulled, run: ollama pull " + model)
                continue
        except Exception as e:
            print("CANDIDATE SKIP - cannot reach LLM: " + str(e)[:100])
            continue
        try:
            cand = ask_llm(base, model, timeout, temp, readme, 1, "", "")
            desc = str(cand.get("description") or "").strip()
            topics = cand.get("topics") or []
            nbytes = len(desc.encode("utf-8"))
            ok = bool(desc) and nbytes <= DH_DESC_MAX_BYTES and len(topics) == 6
            # Score: shorter is better, capital first letter is better, ends with period is better
            score = 0
            if ok:
                score = 100 - nbytes
                if desc and desc[0].isupper():
                    score += 10
                if desc.endswith("."):
                    score += 5
            print("CANDIDATE - " + model + " - " + str(nbytes) + " bytes - " + ("OK score=" + str(score) if ok else "REJECT"))
            print("  " + desc)
            release_llm(base, model)
            results.append({"model": model, "description": desc, "topics": [str(x).lower().strip().replace(" ", "-") for x in topics], "bytes": nbytes, "ok": ok, "score": score if ok else -1})
        except Exception as e:
            print("CANDIDATE FAIL - " + model + " - " + str(e)[:200])
    release_all_llm(base, candidates)
    good = [r for r in results if r["ok"]]
    if not good:
        raise LlmBlocked("All LLM candidates failed or too long. Write manifest manually using docs/frontpage.sample.json, then run manifest push.")
    good.sort(key=lambda x: x["score"], reverse=True)
    picked = good[0]
    print("PICKED: " + picked["model"] + " - " + picked["description"])
    data = {
        "project": repo,
        "shared": {"name": repo, "description": picked["description"], "homepage": homepage, "overview_file": "README.md", "topics": picked["topics"], "license": "GFGF-2GF"},
        "github": {"description_from": "shared.description", "homepage_from": "shared.homepage", "topics_from": "shared.topics", "has_issues": True, "has_projects": True, "has_wiki": False, "has_discussions": False, "has_downloads": True},
        "dockerhub": {"description_from": "shared.description", "overview_from": "shared.overview_file"},
    }
    os.makedirs(os.path.dirname(os.path.abspath(output_path)) or ".", exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
        f.write("\n")
    return data

def release_llm(base, model):
    # Release model from VRAM ASAP after work. Do not wait for Sablier.
    # Sablier will sleep Ollama itself after 30 mins, we only free VRAM now.
    try:
        body = json.dumps({"model": model, "keep_alive": 0}).encode()
        req = urllib.request.Request(base.replace("/v1", "") + "/api/generate", data=body, headers={"Content-Type": "application/json"}, method="POST")
        urllib.request.urlopen(req, timeout=10).read()
        print("VRAM RELEASED - " + model)
    except Exception as e:
        print("VRAM RELEASE SKIP - " + model + " - " + str(e)[:100])

def release_all_llm(base, models):
    for m in (models or []):
        release_llm(base, m)
