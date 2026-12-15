# gh-dh-issues - Product Description

## Purpose

Collect GH and Docker Hub user feedback into one numbered report for an AI team, without reading every repo one by one.

## What it collects

- GH: issues, issue comments, PR comments, per repo.
- DH: repo info, repo comments, per repo.
- Original user wording is kept verbatim.
- Items are numbered 1 to N.

## Report format

- File: output/feedback-YYYYMMDD-HHMMSS.md
- Sort order: Account, then GH / DH, then repo, then datetime.
- Datetime format: DD/MM/YYYY HH:MM:SS MYT (Day).
- Timezone is configurable via --tz, default +8.

## CLI

### Fetch

- ./issues fetch --all
- ./issues fetch -s gh --all
- ./issues fetch -s dh -r breeze-tts -m dec -y 2026
- ./issues fetch -s gh -m july -y 2026 --tz +8
- ./issues fetch --all -a account-name

### List

- ./issues list
- ./issues list -s gh
- ./issues list -s dh -a account-name

### Health and Status

- ./issues health
- ./issues status
- Both run the same check.
- Checks: config file exists, token presence plus length only, output folder writable, GH API reachable plus repo count, DH API reachable plus repo count.
- Output ends with STATUS: HEALTHY or STATUS: UNHEALTHY.
- Token values are never printed.

### Account CLI

- ./issues account list - list accounts, token values hidden, shows length only.
- ./issues account add -s gh/dh --name name [--token token] - add or update account in accounts: block. Omit --token to be prompted without echo.
- ./issues account remove -s gh/dh --name name - remove account from accounts: block only.
- Legacy single-account mode still works when accounts: block is absent or empty.

## Config files

- config.yaml - real config, real tokens, in .gitignore, never commit.
- config.yaml-template - blank form with PASTE placeholders, safe to commit.
- config.yaml-example - filled mockup with ExampleMockup fake tokens, 2 accounts per source, safe to commit.

## Dev.sh and CG

- ./scripts/dev.sh install decides CG_AVAILABLE once at start and locks it.
- CG_URL default http://127.0.0.1:8440, health path /health, both override via env.
- If CG is available, best-effort pre-fetch via tools/cg-fetch.py.
- If CG is down or tool missing, fall back to internet. Build passes in both cases.
- dev.sh does: capture old image, build, prune dangling plus builder, test list plus account list plus health.

## Docker Compose

- Service: gh-dh-issues
- Image: gh-dh-issues:1.1.0
- Profiles: ondemand
- Restart: no
- No ports
- Traefik and Sablier labels: off

## License

GFGF at 2GF - I got free, I give free. See LICENSE.

## 15/12/2026 - Rule: config.yaml Never Baked Into Docker Image
- Rule: config.yaml with GH/DH tokens must NEVER be COPY into Dockerfile image. Token leak to DH public image if COPY succeeds.
- .dockerignore MUST keep config.yaml excluded. Do NOT remove config.yaml from .dockerignore to fix build.
- Dockerfile MUST NOT contain COPY config.yaml /app/config.yaml. Fix pending for v1.1.0: remove that line.
- Runtime only: ./issues wrapper mounts config.yaml at runtime via -v "$ROOT/config.yaml:/app/config.yaml:ro" for list/fetch/health/status, rw for account add.
- Build failure 15/12/2026 14:35 MYT: ./scripts/dev.sh install for 1.1.0 FAILED at step 5/6 COPY config.yaml, error "/config.yaml: not found", because .dockerignore correctly hid config.yaml from build context.
- Related pending: ./issues wrapper still pins image gh-dh-issues:1.0.0 in 5 docker run places, not bumped to 1.1.0 yet. Bump after Dockerfile fix, separate step.


## 15/12/2026 - Dockerfile Fixed, COPY config.yaml Removed
- Fixed 15/12/2026 14:50 MYT: removed COPY config.yaml /app/config.yaml from Dockerfile. Dockerfile now only COPY requirements.txt + COPY app.
- Rule stands: config.yaml never baked into image, .dockerignore keeps config.yaml excluded, runtime mount only via ./issues wrapper.
- Next pending: ./issues wrapper still pins gh-dh-issues:1.0.0 in 5 places, bump to 1.1.0 next, separate step. Rebuild 1.1.0 after that.

## 15/12/2026 - issues Wrapper Bump 1.0.0 to 1.1.0
- Fixed 15/12/2026 14:55 MYT: ./issues wrapper, 5 docker run places bumped from gh-dh-issues:1.0.0 to gh-dh-issues:1.1.0.
- Places: health/status, account add rw, account other, list, fetch/report. Manifest branch unchanged, still host python3 -m app.cli, no Docker image pin.
- Next: rebuild Docker 1.1.0 with fixed Dockerfile, then commit Dockerfile + issues + notes, then push DH 1.1.0.

## 15/12/2026 - Build 1.1.0 PASS After Dockerfile Fix
- Built 15/12/2026 15:05 MYT: ./scripts/dev.sh install, IMAGE gh-dh-issues:1.1.0, BUILD DONE 5/5 steps, no COPY config.yaml error.
- Test CLI: LIST OK GH 12 repos DH 13 repos, ACCOUNT LIST OK token length only GH 40 DH 36, HEALTH OK STATUS HEALTHY GH 12 DH 13.
- Image tags local: gh-dh-issues:1.1.0 + gh-dh-issues:latest. DH push pending, GH push + tag 1.1.0 pending.

## 15/12/2026 - DH Push 1.1.0 DONE, GH Push Pending
- DH push 15/12/2026 15:15 MYT: xchaix74/gh-dh-issues:1.1.0 + latest, both digest sha256:9dab048601d01c79dfc604b0680573ba60562c97ad8b9f45c40bb16c4ad6e84e, size 856.
- GH push + tag 1.1.0 NOT DONE yet. DH category manual Developer Tools NOT DONE yet.
- v1.1.0 NOT closed yet. Remaining: GH push + tag, DH category manual, audience decision note, No.2 dedup, No.3 status, No.4 export + search, manifest.py dead code fix.

## 15/12/2026 - GH Push + Tag 1.1.0 DONE
- GH push 15/12/2026 15:25 MYT: git push origin main, f0eb27b..35be89c main -> main, 33 objects.
- GH tag: git tag 1.1.0, git push origin 1.1.0, new tag 1.1.0 -> 1.1.0.
- DH + GH both DONE for 1.1.0 code + image.
- Remaining for 1.1.0 close: DH category manual Developer Tools, audience decision note in PRODUCT-DESCRIPTION, No.2 dedup, No.3 status, No.4 export + search, manifest.py dead code fix.

## 15/12/2026 - Audience Decision: Single User Owner Only, CLI Only, No HA
- Audience: single user, owner only. One person only runs this tool, via PuTTY / SSH, on-demand, when owner wants it.
- Not multi-user. No 10 people pressing fetch at same time. No other user competing. No outsider stealing token.
- Mode: CLI only for v1.1.0. CLI = run, finish, die. No daemon, no always-on server, no HA.
- HA vs Sablier vs CLI: HA and Sablier are NOT used by this app itself. This app does not stay awake. LCW handles HTTP serving to internet if needed. This app stays CLI, LCW is the one that serves HTTP.
- Token safety follows single-user rule: config.yaml stays on host, mounted read-only / read-write at runtime, never baked into Docker image, never committed to GH.

## 15/12/2026 - Design No.2 Dedup, No.3 Status, No.4 Export + Search
- No.2 Dedup: group same feedback into 1. Dedup key = repo + normalized title + normalized body. Normalized = lowercase, strip, collapse spaces. Keep earliest datetime as main item. Show count x N same feedback, list all source Links in group. Total in report = total groups, not total raw items. Raw count also shown for audit.
- No.3 Status: each group has status planned / doing / done. Default planned on first seen. Status persists across fetch, fetch must NOT reset status. CLI to change status later, not auto.
- No.4 Export + Search: fetch writes 3 files same timestamp: .md + .json + .csv. JSON = list of groups with dedup count + status. CSV = flat rows, one row per group. CLI adds --label and --search filters for list / fetch. --label filters by kind / label, --search filters by substring in title + body.
- Order: implement No.2 first, then No.3, then No.4. One feature one commit. Do NOT mix.

## 15/12/2026 - No.2 Dedup DONE, Test PASS
- Dedup key = repo + normalized title + normalized body. Normalized = lowercase, strip, collapse spaces.
- Keep earliest datetime as main item. Main chosen by parse datetime, NOT by sort order.
- Report header: Total = groups, Raw = items, plus Dedup line.
- Group with count > 1 shows [xN same feedback], plus Same feedback also seen in list, excluding main item.
- Test fake 3 items: GH 10:00 + DH 11:00 same, GH 12:00 different. Result: Total 2 groups, Raw 3, main GH 10:00, also seen DH 11:00. PASS.
- Bug found in test 1: main was DH 11:00 because sort DH before GH. Fixed: main = earliest datetime.
- Bug found in test 2: also seen showed main itself. Fixed: also seen excludes main by identity.

## 15/12/2026 - No.3 Status Detail Design
- Status file: output/status.json, separate from report. Key = dedup key (repo + normalized title + normalized body). Value = status + updated datetime.
- Status values: planned / doing / done only. Default planned on first seen. Fetch must NOT reset existing status.
- build_report reads status.json if exists, applies status per group, shows [status: X] per group line.
- CLI: status list shows all groups + status. status set --repo <repo> --title <substring> --status <planned|doing|done> updates one group, creates entry if not exists.
- Status file is runtime data, NOT committed to GH. Same rule as config.yaml: local only.

## 15/12/2026 - No.3 Status DONE, Test PASS
- New file app/status.py: status store output/status.json, key = dedup key, value = status + updated datetime.
- Report shows [status: X] per group. Default planned, fetch / rebuild must NOT reset.
- CLI: status list shows all, status set --repo --title --body --status updates one group.
- Test: BEFORE planned, SET doing, REBUILD still doing, CLI SET done, LIST shows done. PASS.
- Bug found: duplicate health parser, status patch added second health parser. Fixed: removed duplicate, health stays single.
- Breaking change: status is NO LONGER alias for health. health stays as health, status is now group status.
- Test data cleaned: output/status.json + 3 fake feedback test files removed after test.

## 15/12/2026 - No.4 Export + Search Detail Design
- Export: fetch writes 3 files same timestamp: .md + .json + .csv. JSON = list of groups with dedup count + status + all links. CSV = one row per group: nombor, datetime, source, repo, kind, author, title, count, status, url.
- Search: CLI fetch / list add --label and --search. --label filters by kind substring, example issue, dh-repo-info. --search filters substring in title + body, case-insensitive.
- Filter applies BEFORE dedup, so Total groups follows filtered result.
- JSON / CSV are runtime output in output/, NOT committed, same rule as report .md.

## 15/12/2026 - No.4 Export + Search DONE, Test PASS
- Export: build_report writes .md + .json + .csv same timestamp. JSON = groups with count + status + also_seen. CSV = one row per group, columns nombor, datetime, source, repo, kind, author, title, count, status, url.
- Search: fetch --label filters kind substring, --search filters title + body substring case-insensitive, filter BEFORE dedup. list --search filters repo name.
- Test fake 2 items: JSON count + status correct, CSV 2 rows, SEARCH malay True/False correct, LABEL issue True, dh-repo-info False. PASS.
- Bug found: list --label --search args added but cmd_list not using them. Fixed: list --search filters repo name.
- Cleanup: test files feedback-20261215-075455.md/.json/.csv removed.

## 15/12/2026 - Manifest Dead Code Fix DONE, Test PASS
- app/manifest.py _parse_github_remote: removed 4 dead lines after return. Old: repo = m.group(2) + .git strip + return m.group(1), repo. m undefined, never reached, would crash NameError if reached.
- Test: GH URL -> ('xchaix74', 'gh-dh-issues'), non-GH -> ('', ''). PASS.

## 15/12/2026 - 1.1.0 Rebuild + DH Push + Tag Move DONE
- Rebuild: ./scripts/dev.sh install, CG NOT AVAILABLE fallback internet, BUILD DONE, image 799135eaf203 replaces 9dab048601d0.
- Test in Docker: list GH 12 DH 13 OK, account list OK token length only, health HEALTHY.
- DH push: xchaix74/gh-dh-issues:1.1.0 + latest, digest sha256:2a2d6f51261e74fa9388952ec460da4a17d320569e36f87de3f56f82943dfa1b size 856, both same.
- GH tag move: tag 1.1.0 deleted from 35be89c, recreated at 5198f72 HEAD main, pushed. Tag now includes No.2 + No.3 + No.4 + manifest fix.
- Remaining for 1.1.0 close: DH category manual Developer Tools in DH web only.

## 15/12/2026 - README Updated to 1.1.0
- README What it does: added v1.1.0 Dedup, Status, Export, Search lines.
- README Commands: added fetch --label, fetch --search, list --search, status list, status set.
- README Health and Status: added status list / set, status stored in output/status.json, fetch does NOT reset.
- README Docker Hub: image changed from 1.0.0 to 1.1.0, pull 1.1.0.
- Reason: DH overview was still showing old 1.0.0 README. README must be updated first, then manifest build + push to refresh DH overview.

## 15/12/2026 - Manifest Build + Push 1.1.0 Overview DONE
- Manifest build: PICKED qwen2.5:7b, 67 bytes, cli tool fetching gh and docker hub feedback into a markdown report. Topics cli, gh, docker, report, feedback, markdown.
- Manifest push dry-run: Overview 3467 bytes max 25000, VALIDATION OK.
- Manifest push real: GH PATCH 200, GH TOPICS 200, DH LOGIN OK, DH PATCH 200. DONE.
- Result: GH description + topics + DH description + overview now show README 1.1.0 with Dedup + Status + Export + Search.

## 15/12/2026 - FEATURES.md + README.md Corrected From Full Source Code
- FEATURES.md rebuilt from full source code read, 153 lines. README.md corrected to match, 122 lines.
- Truth fix: PR comments + Discussions are NOT shipped. GH client skips PR items. No discussions API call. Earliest 08:30 idea listed them, code never did.
- Truth fix: report --format, list --label, fetch --all parsed but NOT used. Wrapper ./issues does NOT pass --label / --search.
- Truth fix: manifest build uses build_manifest_multi only. build_manifest_with_llm + check_llm_gate + overview_for_push are dead code, never called.
- Truth fix: config tarik.*, output.format/susun_ikut/nama_fail/simpan_ayat_asal, cli.* are NOT read by code. Template has NO llm block, manifest then defaults to qwen2.5:7b.
- Truth fix: CSV has NO account / body columns. JSON has both. Health checks FIRST account per source only.
- No invented 0.1 / 0.2 / 0.3 versions.

## 15/12/2026 - BUGS-0-110 + PLAN-110-120-120N Added
- docs/BUGS-0-110.md added, 188 lines, BUG-01 to BUG-12, all OPEN. From full source code read, not chat memory.
- BUG-01 report sort string DD/MM/YYYY wrong chronology. BUG-02 DH JWT cache single global wrong for multi-account. BUG-03 comments cut silently above 100. BUG-04 manifest push legacy token only. BUG-05 dead manifest functions. BUG-06 dead args. BUG-07 wrapper drops --label / --search. BUG-08 template keys not read. BUG-09 health first account only. BUG-10 template no llm block. BUG-11 collect_all swallows repo errors. BUG-12 status key collides when body empty.
- docs/PLAN-110-120-120N.md added, 138 lines. Era 110-120 = v1.1.1 bugfix only, no new features. Era 120 = v1.2.0 Recompose + Overview LLM if README over 25000 + Web API REST, each needs owner decision before code. Era 120-N = ideas only, NOT committed.
- No code changed in this docs round. Bugs stay OPEN until fixed + tested + committed one by one.
