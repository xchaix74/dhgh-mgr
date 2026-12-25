# Docker Hub web session: categories cannot be set via the public API,
# so dhgh-mgr drives the DH web UI with Playwright on the host.
# Session state is stored outside the repo, never committed.
import json
import os
import random
import time
import urllib.request

CAT_NAMES = {
    "developer-tools": "Developer tools",
    "integration-and-delivery": "Integration & delivery",
    "api-management": "API management",
    "monitoring-and-observability": "Monitoring & observability",
    "security": "Security",
    "networking": "Networking",
    "languages-and-frameworks": "Languages & frameworks",
    "machine-learning-and-ai": "Machine learning & AI",
    "data-science": "Data science",
    "web-servers": "Web servers",
    "databases-and-storage": "Databases & storage",
    "message-queues": "Message queues",
    "internet-of-things": "Internet of things",
    "operating-systems": "Operating systems",
    "content-management-system": "Content management system",
    "web-analytics": "Web analytics",
}
UA = ("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0 Safari/537.36")

def state_path():
    p = os.environ.get("DHGH_STATE", "").strip()
    if p:
        return p
    home_state = os.path.expanduser("~/.config/dhgh-mgr/dh-state.json")
    if os.path.exists(home_state):
        return home_state
    if os.path.exists("/tmp/dh-state.json"):
        return "/tmp/dh-state.json"
    return home_state

def _human_type(pg, selector, text):
    pg.click(selector)
    for ch in text:
        pg.keyboard.type(ch)
        time.sleep(random.uniform(0.05, 0.16))

def web_login(username):
    import getpass
    from playwright.sync_api import sync_playwright
    password = getpass.getpass("DH password (not shown): ")
    sp = state_path()
    os.makedirs(os.path.dirname(sp), exist_ok=True)
    with sync_playwright() as pw:
        b = pw.chromium.launch(headless=True)
        ctx = b.new_context(user_agent=UA, viewport={"width": 1366, "height": 900})
        pg = ctx.new_page()
        pg.goto("https://hub.docker.com/login", wait_until="domcontentloaded", timeout=60000)
        pg.wait_for_timeout(2500)
        _human_type(pg, "input[name=username]", username)
        pg.wait_for_timeout(random.randint(600, 1200))
        pg.click("button:has-text('Continue')")
        pg.wait_for_selector("input[type=password]", timeout=30000)
        pg.wait_for_timeout(random.randint(800, 1500))
        _human_type(pg, "input[type=password]", password)
        password = ""
        pg.wait_for_timeout(random.randint(600, 1200))
        pg.click("button:has-text('Continue')")
        pg.wait_for_timeout(7000)
        ok = "hub.docker.com" in pg.url and "login" not in pg.url
        if ok:
            ctx.storage_state(path=sp)
            print("DH WEB LOGIN OK, session saved: " + sp)
        else:
            print("ERROR: DH web login did not pass, url: " + pg.url)
            print(pg.inner_text("body")[:1000])
        b.close()
    return 0 if ok else 1

def _read_options(pg):
    out = {}
    for el in pg.query_selector_all("[role=option]"):
        try:
            t = (el.inner_text() or "").strip()
        except Exception:
            continue
        if t:
            out[t] = el.get_attribute("aria-selected") == "true"
    return out

def verify_categories(user, repo):
    url = "https://hub.docker.com/v2/repositories/" + user + "/" + repo + "/"
    d = json.loads(urllib.request.urlopen(url, timeout=60).read())
    return [c.get("slug") for c in (d.get("categories") or [])]

def set_categories(user, repo, slugs):
    from playwright.sync_api import sync_playwright
    want = {CAT_NAMES[s] for s in slugs if s in CAT_NAMES}
    sp = state_path()
    if not os.path.exists(sp):
        print("ERROR: no DH web session at " + sp + ", run: ./dhgh-mgr web-login")
        return 1
    with sync_playwright() as pw:
        b = pw.chromium.launch(headless=True)
        ctx = b.new_context(storage_state=sp, viewport={"width": 1366, "height": 900}, user_agent=UA)
        pg = ctx.new_page()
        pg.goto("https://hub.docker.com/repository/docker/" + user + "/" + repo + "/general",
                wait_until="domcontentloaded", timeout=60000)
        pg.wait_for_timeout(6000)
        if "login" in pg.url:
            print("ERROR: DH web session expired, run: ./dhgh-mgr web-login")
            b.close()
            return 1
        pg.click("[aria-label='Edit categories']")
        pg.wait_for_timeout(2500)
        pg.click("text=Multiple selections")
        pg.wait_for_timeout(2500)
        opts = _read_options(pg)
        print("DH categories before: " + str(sorted(k for k, v in opts.items() if v)))
        for name, selected in opts.items():
            if (name in want) != selected:
                print("toggle: " + name + " " + str(selected) + " -> " + str(name in want))
                pg.click("[role=option]:has-text('" + name + "')")
                pg.wait_for_timeout(random.randint(700, 1300))
                if not _read_options(pg):
                    pg.click("text=Multiple selections")
                    pg.wait_for_timeout(1500)
        pg.keyboard.press("Escape")
        pg.wait_for_timeout(1000)
        pg.click("button:has-text('Update')")
        pg.wait_for_timeout(5000)
        ctx.storage_state(path=sp)
        b.close()
    got = verify_categories(user, repo)
    print("DH VERIFY categories: " + str(got))
    if sorted(got) != sorted(slugs):
        print("ERROR: categories mismatch, want " + str(sorted(slugs)))
        return 1
    print("DH categories OK: " + ", ".join(got))
    return 0

def cmd_web_login(args, cfg):
    user = str(getattr(args, "name", "") or "").strip()
    if not user:
        user = str((cfg.get("user") or {}).get("dockerhub_username") or "xchaix74")
    print("DH web login for: " + user)
    return web_login(user)

def cmd_categories(args, cfg):
    user = str((cfg.get("user") or {}).get("dockerhub_username") or "")
    repo = str(getattr(args, "repo", "") or "").strip()
    slugs = [s for s in str(getattr(args, "set", "") or "").split(",") if s]
    if not repo or not slugs:
        print("ERROR: categories needs --repo NAME --set slug1,slug2")
        return 1
    bad = [s for s in slugs if s not in CAT_NAMES]
    if bad:
        print("ERROR: unknown DH category slug: " + ", ".join(bad))
        return 1
    if len(slugs) > 3:
        print("ERROR: DH max categories is 3")
        return 1
    return set_categories(user, repo, slugs)
