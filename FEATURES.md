# dhgh-mgr - FEATURES by Version

# Code in English, chat in BM.
# Truth rule: only what the source code in this repo actually does.
# Config keys listed as READ only if grep finds code reading them.
# Anything in template/example but never read by code is listed as NOT READ.

## v1.1.0 - Current, code as read 15/12/2026

### Fetch - GH (app/gh_client.py + app/cli.py collect_all)
- List repos: GET /users/{user}/repos, per_page 100, sort updated, type all, pagination until <100 or max_repo (default 100).
- List issues: GET /repos/{owner}/{repo}/issues, state all, sort created asc, per_page 100, pagination until <100 or max_issue_per_repo (default 100).
- PRs are SKIPPED: any item with pull_request key is dropped. PR comments are NOT fetched.
- List issue comments: GET /issues/{number}/comments, per_page 100, ONE page only, no pagination. Comments above 100 are cut.
- Discussions are NOT fetched. No discussions API call exists in code.
- Filter in collect_all: month/year on created_at, repo name or full_name, account name.

### Fetch - DH (app/dh_client.py + app/cli.py collect_all)
- Auth: PAT cannot be used as Bearer. POST /v2/users/login/ with username + PAT as password, get JWT, use Bearer JWT. JWT cached in dict keyed by username lowercase. Fixed in v1.1.1 BUG-02, commit 2fe1cd9. Was one global token in v1.1.0.
- List repos: GET /repositories/{user}/, page_size 100, follow next links until done or max_repo (default 100).
- List repo comments: GET /repositories/{owner}/{repo}/comments/, page_size 100, ONE page only, no pagination.
- DH repo-info item: if repo last_updated matches month/year, add one item kind dh-repo-info with star_count, pull_count, description, link to hub.docker.com/r/{ns}/{name}.
- DH has no issues. Only repo list, repo detail via list, and repo comments exist.

### Fetch filters (app/cli.py)
- --source gh / dh / all, --month, --year, --tz, --repo, --account.
- --label: substring match on kind field, case-insensitive. Example kinds: issue state=open, issue-comment, dh-comment, dh-repo-info. list --label filters GH repos by topics, same substring case-insensitive. Fixed in v1.1.1 BUG-06, commit 6f4fe1e.
- --search: substring match on title + body, case-insensitive.
- Wrapper ./issues DOES pass --label / --search to list + fetch. Fixed in v1.1.1 BUG-07, commit 28c27d9. Report does NOT take them, report parser has no those flags.
- fetch --all DELETED in v1.1.1 BUG-06, commit 6f4fe1e. Parser errors if passed. Fetch always covers all.

### Report (app/report.py)
- Sort: parsed datetime sort by account, then source, then repo, then parsed datetime (parse_dt). Fixed in v1.1.1 BUG-01, commit 5a7bc7a. Was string sort in v1.1.0, DD/MM/YYYY sorted wrong.
- Dedup: group by repo lowercase + normalized title + normalized body. Normalized = lowercase, strip, collapse spaces.
- Dedup main: earliest datetime wins, using parsed datetime from MYT string. Others go to also_seen.
- also_seen: only items that have a URL. DH comments have empty URL, so they never appear in also_seen.
- Output: one timestamp, three files. feedback-YYYYMMDD-HHMMSS.md + .json + .csv.
- MD: groups numbered from nombor_mula, header per account-source, subheader per repo, [xN same feedback], [status: ...], body, Link, Same feedback also seen in, separator ---.
- JSON: full group data including account, body, count, status, url, also_seen list.
- CSV: columns nombor, datetime, source, repo, kind, author, title, count, status, url. CSV has NO account column and NO body column. That is code truth, not an omission in docs.
- Generated line uses MYT: dd/MM/yyyy HH:mm:ss MYT (dddd).
- report command is an alias of fetch. report --format DELETED in v1.1.1 BUG-06, commit 6f4fe1e. Parser errors if passed. Report is always MD + JSON + CSV.

### Status (app/status.py + app/cli.py)
- status list: print all entries sorted by key, repo + status + updated + full key.
- status set: needs --repo, --title, --status, --body. --body REQUIRED in v1.1.1 BUG-12, commit 48ca83a. Empty body rejected, no key collision.
- Valid status only: planned / doing / done. Anything else returns ERROR.
- Key: repo lowercase + normalized title + normalized body. Same key as report dedup.
- New groups default to planned when no entry exists.
- Store: output/status.json, JSON dict, sort_keys True, indent 2.
- status.json is runtime/local only. Never committed. See .gitignore.

### Account (app/cli.py)
- account list: show accounts block yes/no, per GH and DH account name + token presence + length only. Never print token value.
- account add: --source gh/dh, --name required. --token optional. If omitted, prompt with getpass, input hidden, no echo.
- account add updates token if name already exists (case-insensitive), else appends.
- account remove: remove by name, case-insensitive. Error if not found.
- Multi-account: if config accounts.github / accounts.dockerhub exists and non-empty, loop over them. Else use 1 legacy account from user.* + github.token / dockerhub.token.
- Config file: /app/config.yaml in container, else local config.yaml. Save keeps key order, allow_unicode True.

### Health (app/cli.py)
- Check 1: config file exists.
- Check 2: every account token present, length only.
- Check 3: output folder writable, via .health-test write + delete.
- Check 4: GH and DH API reachable via list_repos, count only.
- Check 4 tests ALL accounts per source. Fixed in v1.1.1 BUG-09, commit 60ba75c. Was first account only in v1.1.0.
- Exit 0 HEALTHY, 1 UNHEALTHY. Prints DONE - health OK / FAIL.

### List (app/cli.py)
- list --source gh/dh/all, --tz, --account.
- list --search: substring on repo full_name for GH, namespace/name for DH.
- list --label WIRED in v1.1.1 BUG-06, commit 6f4fe1e. GH repos filtered by topics substring case-insensitive. DH repos have no topics, --label prints NOTE and does not filter DH.
- GH list line: full_name, updated converted to tz, private flag.
- DH list line: namespace/name, star_count, pull_count, last_updated converted to tz.

### Timezone (app/cli.py)
- parse_tz: MYT / MY / MALAYSIA / KUALA LUMPUR / KL = +8. UTC / GMT / Z = 0. Else int after stripping UTC/GMT. Empty = 8.
- convert_dt: input ISO UTC, add tz hours, output dd/MM/yyyy HH:mm:ss LABEL (dddd). LABEL MYT if +8, UTC if 0, else UTC+N.
- match_date: uses raw created_at year/month, before tz conversion. Month accepts jan/january/1/01 and so on.

### Manifest build + push (app/manifest.py + app/cli.py)
- Build uses build_manifest_multi ONLY. No regex fallback.
- Multi: for each model in llm.candidates (default [llm.model or qwen2.5:7b]), check GET {base}/models, skip if model not pulled, skip if LLM unreachable.
- ask_llm: OpenAI-standard POST {base}/chat/completions. Prompt asks for NEW sentence, do NOT copy README sentence. Target 80 bytes, not 100, for margin. Topics must be exactly 6, lowercase, no spaces.
- Special prompt if model name contains malaysian or supa-ai: do not expand abbreviations, use CLI / GH / DH directly, max 90 bytes, 1 sentence, no extra adjectives.
- Score: 100 - bytes + 10 if first letter uppercase + 5 if ends with period. Highest score wins. Reject if description empty, over 100 bytes, or topics != 6.
- VRAM release: after each candidate, POST {base without /v1}/api/generate with keep_alive 0. Prints VRAM RELEASED or VRAM RELEASE SKIP.
- If all candidates fail: LlmBlocked. CLI prints BLOCKED + FIX 1 ollama pull hermes3:3b + FIX 2 write manually from docs/frontpage.sample.json + FIX 3 push command.
- Manifest file: project = repo from git remote, shared name/description/homepage/overview_file/README.md/topics/license GFGF-2GF, github flags, dockerhub pointers.
- GitHub flags in manifest: has_issues True, has_projects True, has_wiki False, has_discussions False, has_downloads True.
- Push: load frontpage.json, resolve *_from pointers to shared values, overview = README.md text exactly as read.
- Validate: description max 100 bytes DH, max 350 chars GH, topics max 20, overview max 25000 bytes, name non-empty, overview non-empty. Fail stops push.
- Push GH: PATCH /repos/{user}/{repo} description + homepage + flags, then PUT /repos/{user}/{repo}/topics names.
- Push DH: POST /v2/users/login/ username + token as password, get JWT, PATCH /v2/repositories/{user}/{repo}/ description + full_description = overview.
- Push --dry-run: validate only, nothing sent.
- Push --source gh / dh / all.
- DH category is MANUAL in DH web. API cannot set it. CLI prints NOTE after push: Add a category -> Developer Tools.
- Overview 1-to-1 rule: if README fits 25000 bytes, use README exactly, no LLM. If too long, LLM summary needed. This is v1.2 work, not in 1.1.0 code path for push.
- DEAD CODE DELETED in v1.1.1 BUG-05, commit e75727b: build_manifest_with_llm, check_llm_gate, overview_for_push removed, 111 lines. CLI only calls build_manifest_multi. LlmBlocked kept, multi still uses it.

### Wrapper ./issues (issues, 50 lines)
- manifest: exec python3 -m app.cli directly, NO docker. Needs local Python + deps + config.yaml in cwd.
- health / status: docker run, config.yaml ro, output mounted.
- account: docker run, config.yaml rw. account add uses -it so getpass prompt works.
- list: docker run, config.yaml ro, NO output mount, passes -s / --tz / -a / --label / --search.
- fetch: docker run, config.yaml ro, output mounted, passes -s / -m / -y / --tz / -r / -a / --label / --search. Fixed in v1.1.1 BUG-07, commit 28c27d9.
- report: docker run, config.yaml ro, output mounted, passes -s / -m / -y / --tz / -r / -a only. Does NOT pass --label / --search, report parser has no those flags.
- Unknown arg: prints issues: unknown arg, skips it, continues.
- Image tag in wrapper: dhgh-mgr:1.1.0.

### Docker + install (Dockerfile, scripts/dev.sh, requirements.txt)
- Base: python:3.12-slim. LABEL project dhgh-mgr, version 1.1.0. WORKDIR /app. COPY requirements.txt, pip install --no-cache-dir. COPY app. ENTRYPOINT python -m app.cli.
- Deps only 2: requests==2.32.3, pyyaml==6.0.2. No other deps.
- dev.sh install only. CONFIG block only: IMAGE_NAME, IMAGE_TAG 1.1.0, CONTAINER_NAME, ROOT, CG_URL default http://127.0.0.1:8440, CG_HEALTH_PATH /health.
- CG decided ONCE at start, locked until finish. If CG healthy, pre-fetch wheels via tools/cg-fetch.py best effort, never fail build. Else internet fallback. Build must PASS in both cases.
- Backup config.yaml with timestamp before build. Capture OLD_IMAGE_ID before build. Build tags 1.1.0 + latest. Prune dangling + builder cache. rmi OLD_IMAGE_ID best effort.
- Test after build: list --source all, account list, health. All with config.yaml ro, health with output mounted.
- .dockerignore excludes: .git, config.yaml, bak files, __pycache__, *.pyc, output/, docs/, README.md, LICENSE, config.yaml-template, config.yaml-example, issues.bak.*.
- .gitignore excludes: config.yaml, output/, __pycache__/, *.pyc, *.bak.*, app/*.bak.*, docs/*.bak.*.

### Config - keys CODE ACTUALLY READS
- user.github_username, user.dockerhub_username.
- github.enabled, github.token, github.api_base, github.max_repo, github.max_issue_per_repo.
- dockerhub.enabled, dockerhub.token, dockerhub.api_base, dockerhub.max_repo.
- output.folder, output.nombor_mula.
- accounts.github[].name/token, accounts.dockerhub[].name/token.
- llm.enabled, llm.base_url, llm.model, llm.candidates, llm.timeout_seconds, llm.max_retries, llm.temperature. Note: max_retries is read by NO code after BUG-05 delete, multi does not retry per model. Key stays in config for compat.
- project.name/version are NOT read by code for behaviour. Version strings in CLI output are hardcoded 1.1.0 in print lines.

### Config - keys in template/example but NOT READ by code
- github.tarik / dockerhub.tarik DELETED from template + example in v1.1.1 BUG-08, commits ee79ae1 + 0308129. Code never read tarik. Setting pr_comments true never fetched PR comments.
- output.format, output.susun_ikut, output.nama_fail, output.simpan_ayat_asal.
- cli.default_source, cli.default_command.
- Template HAS llm block since v1.1.1 BUG-10, commits ee79ae1 + 0308129. llm.model qwen2.5:7b, candidates qwen2.5:7b + hermes3:8b + qwen2.5:3b. Without llm block, manifest multi still defaults to qwen2.5:7b only.
- Template project.version is 1.0.0, stale. Code version is 1.1.0.

### NOT shipped - do not list as features
- PR comments: NOT fetched. GH client drops PR items.
- Discussions: NOT fetched. No API call. Manifest has_discussions False.
- Web API / REST server: NOT in 1.1.0. Planned v1.2.
- Recompose: NOT in 1.1.0. Planned v1.2.
- Overview LLM summary when README over 25000: NOT wired in push path. Push validates and fails if overview over 25000. Planned v1.2.
- HA / Sablier / daemon / run-forever: NOT used by app. App is run-finish-die CLI. LCW handles HTTP serving if needed, outside this repo.
- Multi-user / multi-tenant: NOT in 1.1.0. Single user, owner only, via PuTTY/SSH, on-demand.

## v1.0.0 - Baseline as implied by template + code history
- Template project.version 1.0.0 is the only version marker left for 1.0.0 in config files.
- Do NOT invent 0.1 / 0.2 / 0.3 versions. No code or tag in this repo proves them.
- What 1.0.0 certainly had, because 1.1.0 builds on it and template still carries it: GH + DH fetch, MD report, single legacy account, config.yaml local only, Docker image, GFGF-2GF license.
- 1.1.0 additions proven by code diff scope in this session: dedup grouping, status store + status list/set, export JSON + CSV + fetch --label/--search, manifest dead-code fix (multi path kept, single path dead), DH category manual note.
- If a 1.0.0-only feature list is needed, it must come from git log / tags, not from guessing. Do not write it from memory.

## License
- GFGF @ 2GF - I got free, I give free. Copyright (c) 2026 xchaix74. LICENSE file in repo root.

## Backlog: publish automation (25/12/2026)

One command to publish a project to GH and DH, including new
registration. Learned from codeblock 0.0.1, where the GH repo
had to be created by hand in the web UI.

- Create GH repo via API if missing, set description, topics.
- Push main and version tag via SSH.
- Build and push DH image, version tag and latest.
- Set DH description and overview from README.md.
- Write token separate from the current read token.
- --dry-run first, show plan, write nothing.
- Validate before, verify after, report exit code.

## AI assisted (25/12/2026)
- All node1 apps may use local Ollama AI. Model chosen by task weight.
- Fallback models are mandatory: primary, then smaller local, then freellmapi for a bigger brain.
- After use, offload immediately. Never leave a model loaded.
- Notifications via /usr/local/bin individual tools (tg-notify, wa-notify, signal-notify, email-notify). Notihub unified not operating yet.
