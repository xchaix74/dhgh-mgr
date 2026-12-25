# dhgh-mgr - manifest build and push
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

def load_manifest(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)

def resolve_manifest(data, root):
    # One manifest file, two different frontpages.
    # shared = default for both. github/dockerhub blocks override per source:
    # description, homepage, overview_file, topics (GH), categories (DH).
    # Legacy *_from pointers are ignored, fallback to shared covers them.
    shared = data.get("shared") or {}
    outs = {}
    for src in ("github", "dockerhub"):
        block = dict(data.get(src) or {})
        for key in ("description", "homepage", "topics", "categories"):
            val = block.get(key)
            if val is None or val == "" or val == []:
                val = shared.get(key)
            block[key] = list(val) if key in ("topics", "categories") else (val or "")
        ofile = block.get("overview_file") or shared.get("overview_file") or "README.md"
        block["overview_file"] = ofile
        block["overview"] = _read_text(os.path.join(root, ofile))
        outs[src] = block
    return {
        "name": shared.get("name") or "",
        "description": shared.get("description") or "",
        "homepage": shared.get("homepage") or "",
        "topics": outs["github"]["topics"],
        "categories": outs["dockerhub"]["categories"],
        "overview": outs["dockerhub"]["overview"],
        "github": outs["github"],
        "dockerhub": outs["dockerhub"],
    }


def validate_manifest(resolved):
    errors = []
    gh = resolved.get("github") or {}
    dh = resolved.get("dockerhub") or {}
    gh_desc = gh.get("description") or ""
    if len(gh_desc) > GH_DESC_MAX_CHARS:
        errors.append("github.description is " + str(len(gh_desc)) + " chars, GH max is " + str(GH_DESC_MAX_CHARS))
    dh_desc = dh.get("description") or ""
    if len(dh_desc.encode("utf-8")) > DH_DESC_MAX_BYTES:
        errors.append("dockerhub.description is " + str(len(dh_desc.encode("utf-8"))) + " bytes, DH max is " + str(DH_DESC_MAX_BYTES))
    topics = gh.get("topics") or []
    if len(topics) > GH_TOPICS_MAX:
        errors.append("github.topics count is " + str(len(topics)) + ", GH max is " + str(GH_TOPICS_MAX))
    for src, block in (("github", gh), ("dockerhub", dh)):
        overview = block.get("overview") or ""
        if len(overview.encode("utf-8")) > OVERVIEW_MAX_BYTES:
            errors.append(src + ".overview is " + str(len(overview.encode("utf-8"))) + " bytes, max is " + str(OVERVIEW_MAX_BYTES))
        if not overview:
            errors.append(src + ".overview is empty, check overview_file")
    known = {"networking", "security", "languages-and-frameworks", "integration-and-delivery", "message-queues", "api-management", "internet-of-things", "machine-learning-and-ai", "developer-tools", "data-science", "web-servers", "operating-systems", "content-management-system", "databases-and-storage", "monitoring-and-observability", "web-analytics"}
    cats = dh.get("categories") or []
    if len(cats) > 3:
        errors.append("dockerhub.categories count is " + str(len(cats)) + ", DH max is 3")
    for c in cats:
        if c not in known:
            errors.append("unknown DH category slug: " + str(c))
    if not resolved.get("name"):
        errors.append("shared.name is empty")
    return errors

class LlmBlocked(Exception):
    pass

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
        repo = "dhgh-mgr"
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
