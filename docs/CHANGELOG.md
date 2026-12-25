# gh-dh-issues - CHANGELOG

## 15/12/2026 08:30:00 MYT (Tuesday) - Projek Bermula Dan Config.yaml Siap
- Buat folder projek: /opt/04-my-apps/gh-dh-issues
- Buat fail: /opt/04-my-apps/gh-dh-issues/config.yaml
- Nama projek disahkan: gh-dh-issues, bukan gh-dh-feedback.
- Keputusan config: Credential dalam config.yaml sahaja, bukan .env, bukan hidden file.
- Keputusan stack: Docker + Python + CLI, bukan bash script biasa, tidak perlu `gh` CLI.
- Isi config.yaml: github_username xchaix74, dockerhub_username xchaix74, github api_base https://api.github.com, dockerhub api_base https://hub.docker.com/v2, tarik issues open/closed, issue comments, pr comments, discussions untuk GH, tarik repo comments, stars, pulls untuk DH, max_repo 100, output folder output, format md.

## 15/12/2026 08:30:00 MYT (Tuesday) - Insiden Token DH Bocor Dan Tindakan
- Insiden: Arahan `cat ~/.docker/config.json` menyebabkan 3 token DH terpapar dalam chat.
- Token terjejas: Docker Hub login, access-token, refresh-token.
- Token tidak terjejas: GitHub, sebab `gh` tidak dipasang di node1.
- Tindakan pemilik: Revoke 2 token DH lama di Docker Hub, buat token baru, kekal 1 token baru sahaja.
- Tindakan node1: `docker logout` dan `docker login -u xchaix74` dengan token baru, Login Succeeded.
- Tindakan projek: Fail config.yaml ditanda JANGAN PUSH KE GITHUB, akan dimasukkan dalam .gitignore pada langkah seterusnya.

## 15/12/2026 08:30:00 MYT (Tuesday) - Langkah 2 Hingga 6 Siap
- Langkah 2: Dockerfile siap.
- Langkah 3: requirements.txt siap.
- Langkah 4: app/cli.py dan app/__init__.py siap.
- Langkah 5: scripts/dev.sh siap.
- Langkah 6: Test install PASS, BUILD DONE, INSTALL DONE.

## 15/12/2026 08:45:00 MYT (Tuesday) - Masuk DC4
- Backup DC4 dibuat sebelum tambah service.
- Service gh-dh-issues ditambah dalam /opt/04-my-apps/docker-compose.yml, line 706.
- Validate pertama GAGAL sebab labels null.

## 15/12/2026 09:00:00 MYT (Tuesday) - Fix DC4 Labels Dengan yq Dan Docs Dibuat Semula
- Fix DC4: `yq -i '.services."gh-dh-issues".labels = []'`.
- Validate kedua PASS: `docker compose config -q` keluar `DC4 VALID`.
- Masalah docs: Folder docs/ tidak wujud pada cubaan pertama, jadi `cat >>` gagal dengan `No such file or directory`.
- Fix docs: `mkdir -p /opt/04-my-apps/gh-dh-issues/docs`, lepas tu buat semula PRODUCT-DESCRIPTION.md dan CHANGELOG.md dengan isi penuh.
- Status token: Token GH dan token DH baru sudah diisikan oleh pemilik dalam config.yaml.

## 15/12/2026 09:15:00 MYT (Tuesday) - Langkah 7 Hingga 12 Siap, Fetch Sebenar Jalan
- Langkah 7: app/gh_client.py siap, tarik repo + issues + issue comments dari GH API.
- Langkah 8: app/dh_client.py siap, tarik repo + komen dari DH API.
- Langkah 9: app/report.py siap, bina report MD susun GH/DH > repo > datetime, nombor 1,2,3...N, simpan ayat asal.
- Langkah 10: app/cli.py diganti penuh, fetch dan report sambung ke gh_client, dh_client, report.
- Langkah 11: Test list PASS, GH 11 repo keluar, DH mula-mula ERROR 401 sebab PAT tidak boleh guna terus sebagai Bearer.
- Fix DH auth: dh_client.py diganti, login POST /v2/users/login/ dengan username + PAT untuk dapat JWT, lepas tu guna JWT sebagai Bearer.
- Test list kedua PASS: GH 11 repo, DH 12 repo, extra DH openpronounce yang tiada di GH.
- Langkah 12: fetch --all PASS, Jumlah item dikutip 12, Report siap output/feedback-20261215-003346.md.
- Hasil fetch sebenar 15/12/2026: GH 0 issues / 0 komen, DH 0 komen, DH 12 item dh-repo-info sahaja. Ini data sebenar, bukan tool rosak.

## 15/12/2026 09:20:00 MYT (Tuesday) - Gitignore Dan Bersih Docs
- Fail .gitignore dibuat, isi config.yaml, output/, __pycache__/, *.pyc, *.bak.* supaya token tidak ter-push ke GitHub.
- Bersihkan PRODUCT-DESCRIPTION.md: Buang markup entity GitHub yang termasuk masa copy dari chat, ganti dengan perkataan GitHub biasa.
- Fail CHANGELOG.md dikemaskini untuk Langkah 7 hingga 12.

## 15/12/2026 09:55:00 MYT (Tuesday) - Langkah 15 Dan 16, CLI Pendek issues Dan Filter Bulan Tahun
- Masalah: Arahan docker run panjang, susah taip setiap kali, dan fetch -s gh -m july -y 2026 tidak tapis, tetap keluar 12 item.
- Punca: Wrapper issues lama tidak hantar -s / -m / -y ke Docker, dan app/cli.py tidak ada kod tapis source / bulan / tahun.
- Fix Langkah 15: Buat fail wrapper /opt/04-my-apps/gh-dh-issues/issues, chmod +x, arahan jadi ./issues list / ./issues fetch -s gh -m july -y 2026.
- Fix Langkah 16A: Ganti app/cli.py penuh, tambah MONTHS jan-dec, norm_source gh/dh/all, match_date ikut YYYY-MM, dan arg --source -s, --month -m, --year -y untuk fetch dan report.
- Fix Langkah 16B: Ganti wrapper issues dengan parser while shift yang betul, hantar -s, -m, -y ke dalam Docker.
- Test filter PASS: fetch -s gh -m july -y 2026 Jumlah 0, fetch -s dh -m dec -y 2026 Jumlah 10.
- Kajian projek seiras: gh CLI, gitcrawl, ghr, docker-hub CLI, Vinkius sudah ada, tapi semua GH saja atau DH saja. Projek ini gabung GH + DH dalam 1 report ikut GH/DH > repo > datetime untuk hantar ke team AI, jadi masih beza.

## 15/12/2026 09:28:50 MYT (Tuesday) - Langkah 19 Single Repo PASS + Langkah 20 Multi Account Fallback PASS
- Langkah 19: tambah --repo / -r pada fetch/report + wrapper issues. Test: ./issues fetch -s dh -r breeze-tts -m dec -y 2026 -> Jumlah item dikutip: 1, report feedback-20261215-012726.md, item 1 [08/12/2026 19:43:19 MYT (Tuesday)] xchaix74/breeze-tts.
- Langkah 18 lanjutan: list terminal pun sudah format manusia baca. Test: ./issues list -s dh --tz +8 -> updated: 08/12/2026 19:43:19 MYT (Tuesday), bukan lagi 2026-12-08T11:43:19.986378Z.
- Langkah 20: tambah get_accounts() + sub_cfg() + --account / -a pada fetch/report + wrapper. Config lama tanpa accounts: masih jalan (fallback 1 akaun). Config baru dengan accounts: github/dockerhub list akan diloop satu-satu.
- Bug fix Langkah 20: NameError copy is not defined pada sub_cfg. Fix: tambah import copy di atas app/cli.py. Retest: ./issues fetch -s dh -r breeze-tts -m dec -y 2026 -> Jumlah item dikutip: 1, report feedback-20261215-012850.md.
- Belum siap: report.py belum group ikut account. Item sudah ada field account, tapi report masih group ikut GH/DH > repo sahaja. Perlu patch report.py selepas CAT.

## 15/12/2026 09:30:31 MYT (Tuesday) - Langkah 21 Report Group Ikut Akaun PASS
- Ganti app/report.py penuh: tambah account_of() + susun ikut account > source > repo > datetime.
- Header report tukar ke: Susun ikut: Akaun > GH / DH > repo > datetime.
- Tajuk seksyen tukar ke: ## xchaix74 - DH, bukan lagi ## DH sahaja. Kalau item lama tanpa field account, fallback ambil dari repo sebelum /.
- Test: ./issues fetch -s dh -r breeze-tts -m dec -y 2026 -> Jumlah item dikutip: 1, report feedback-20261215-013031.md, item 1 [08/12/2026 19:43:19 MYT (Tuesday)] di bawah ## xchaix74 - DH / ### xchaix74/breeze-tts.

## 15/12/2026 09:40:00 MYT (Tuesday) - Config Template Rebuilt To Match Production
- Before: config.yaml-template only 19 key lines, PROD 37 key lines, only 10 keys matched.
- Missing keys in old template: project, github.api_base, github.tarik.*, github.max_repo, github.max_issue_per_repo, dockerhub.api_base, dockerhub.tarik.*, dockerhub.max_repo, output.format, output.susun_ikut, output.nama_fail, output.simpan_ayat_asal, cli.default_source, cli.default_command.
- Fix: rebuilt config.yaml-template from production config.yaml structure, token values replaced with PASTE_TOKEN_HERE / PASTE_GH_TOKEN_HERE / PASTE_DH_TOKEN_HERE.
- Verification: first-word-to-colon diff shows PROD ONLY: [] and TEMPLATE ONLY: ['accounts'].
- accounts: block is the only intentional difference. PROD still uses legacy single-account mode, template shows accounts: as optional multi-account example.
- .gitignore already contains config.yaml, output/, __pycache__/, *.pyc, *.bak.*, app/*.bak.*, docs/*.bak.*. config.yaml-template is NOT ignored, safe to commit.
- git check-ignore failed with "not a git repository" because project folder is not yet git init. That is normal, not a .gitignore error.

## 15/12/2026 09:55:00 MYT (Tuesday) - Account CLI + Health/Status + Dev.sh CG + Prune PASS
- Added account CLI in app/cli.py: account list / account add --source gh/dh --name <name> [--token <token>] / account remove --source gh/dh --name <name>.
- account list shows name + token presence + token length only. Token values are never printed.
- account add saves to accounts: block in config.yaml. If --token is omitted, prompt uses getpass without echo.
- account remove deletes from accounts: block only. Legacy single-account settings are untouched.
- Test with dummy: add test-dummy GH FAKE token length 30 -> list shows test-dummy -> remove test-dummy -> list back to xchaix74 legacy, accounts.github [], legacy token length still 40. PASS.
- Added health / status in app/cli.py: checks config file exists, token presence + length, output folder writable, GH API reachable + repo count, DH API reachable + repo count. Prints STATUS: HEALTHY / UNHEALTHY.
- Test: ./issues health and ./issues status both show HEALTHY, GH repos 11, DH repos 12.
- Wrapper issues updated: health/status use ro config + output mount, account uses rw config mount, account add uses -it for getpass prompt, list/fetch/report keep ro config mount.
- dev.sh rebuilt: CG_AVAILABLE decided once at start and locked, CG_URL default http://127.0.0.1:8440 + /health, CG pre-fetch best-effort only via tools/cg-fetch.py if present, fallback to internet if CG down or tool missing. Build must PASS with or without CG.
- dev.sh now does: capture OLD_IMAGE_ID -> build -> docker image prune dangling -> docker builder prune -> rmi OLD_IMAGE_ID -> test list + account list + health.
- Test install: CG: NOT AVAILABLE, CG_AVAILABLE=0 (locked), BUILD DONE, PRUNE DONE, list OK, account list OK, health HEALTHY, INSTALL DONE. PASS.
- Added config.yaml-example with mockup data: example-user, fake tokens ghp_ExampleMockup... and dckr_pat_ExampleMockup..., 2 accounts per source to show multi-account shape. Safe to commit.
- Files: config.yaml = real, never commit. config.yaml-template = blank form PASTE_..., safe to commit. config.yaml-example = filled mockup ExampleMockup..., safe to commit.

## 15/12/2026 10:15:00 MYT (Tuesday) - README + Dockerignore Rebuild + Entity Tag Cleanup PASS
- Housekeeping: moved 33 .bak files to /tmp/gh-dh-issues-bak-20261215, removed app/__pycache__, tree clean, health still HEALTHY.
- Rebuilt README.md via Python chr() to avoid chat CSS stripping of * and _ symbols.
- Rebuilt .dockerignore via Python chr(): restored *.bak.*, __pycache__/, *.pyc correctly.
- Fixed chat-injected entity tags in README.md: 2 occurrences of entity tag for GitHub word replaced with plain GitHub. Root cause was BAR char: file uses chr(166) broken bar, not chr(124) pipe. After fix BAD BEFORE 2, BAD AFTER 0, ENTITY LEFT False.
- Verified: grep -c entity- = 0, README clean.

## 15/12/2026 10:25:00 MYT (Tuesday) - Git Init PASS, Config Safe
- git init done, branch master, renamed to main before first commit.
- git add -A -n shows 17 files to commit.
- config.yaml NOT in add list. Only config.yaml-template and config.yaml-example are in list. Safe to commit.
- output/ NOT in add list, correctly ignored.
- CHANGELOG.md entity-tag cleanup: BAD BEFORE 2, BAD AFTER 0, CLEAN.

## 15/12/2026 10:25:00 MYT (Tuesday) - Git Init PASS, Config Safe
- git init done, branch master, renamed to main before first commit.
- git add -A -n shows 17 files to commit.
- config.yaml NOT in add list. Only config.yaml-template and config.yaml-example are in list. Safe to commit.
- output/ NOT in add list, correctly ignored.
- CHANGELOG.md entity-tag cleanup: BAD BEFORE 2, BAD AFTER 0, CLEAN.

## 15/12/2026 10:35:00 MYT (Tuesday) - README + Product Description Cleanup PASS
- Removed privacy line from README.md and docs. Docs are English only.
- Rewrote README.md in nano: What it does, Quick start, Commands, Config files, Multi-account, Health and Status, Dev.sh and CG, Docker Hub, Docs, License.
- Rewrote docs/PRODUCT-DESCRIPTION.md in nano, English only: Purpose, What it collects, Report format, CLI Fetch List Health Account, Config files, Dev.sh and CG, Docker Compose, License.
- Verified: grep Code and docs = 0, grep Chat in = 0. GONE.

## 15/12/2026 10:45:00 MYT (Tuesday) - CHANGELOG Restore From Git PASS
- CHANGELOG.md content was accidentally deleted in nano.
- Restored from git with git checkout -- docs/CHANGELOG.md, back to committed version 9118d59.
- Re-added missing entries 10:25 and 10:35 via nano paste.
- Verified with wc -l and tail, content back.

## 15/12/2026 11:00:00 MYT (Tuesday) - Push GH + DH PASS
- Pushed 2 commits to GH, branch main.
- Pushed image xchaix74/gh-dh-issues:1.0.0 and :latest to DH.
- Verified with git remote -v and docker pull.


## 15/12/2026 11:05:00 MYT (Tuesday) - Push GH PASS
- gh CLI not found in node1, used curl to API instead, token read from config.yaml without printing.
- Created public repo xchaix74/gh-dh-issues via API.
- git remote add origin https://github.com/xchaix74/gh-dh-issues.git
- git push -u origin main PASS, 28 objects, new branch main -> main.
- Verified: git remote -v shows origin, git log shows c1576a3 on origin/main.

## 15/12/2026 11:10:00 MYT (Tuesday) - Push DH PASS, v1.0.0 DONE
- docker tag gh-dh-issues:1.0.0 to xchaix74/gh-dh-issues:1.0.0 and :latest.
- docker push :1.0.0 PASS, digest sha256:21a71f90b4c9a5bca300321422066ec5a6216a62c527758ad732e0c468cc804e.
- docker push :latest PASS, same digest.
- Verified: docker pull xchaix74/gh-dh-issues:1.0.0, Status Image is up to date.
- GH + DH both DONE. Project v1.0.0 closed.

## 15/12/2026 04:50:00 MYT (Tuesday) - Manifest v1.1 - Supa-AI Removed, 3 LLM Keep
- Manifest build: 3 LLM sequential compare, pickup wisest, release VRAM ASAP after each candidate, {"models":[]} after build.
- PICKED stable: hermes3:8b - "CLI that fetches GH + Docker Hub issues into numbered reports per account." - 76 bytes.
- Supa-AI/malaysian-llama-3.2-3b-instruct:q8_0 REMOVED from candidates: pandai bersembang BM saja, tidak sesuai untuk description pendek max 100 bytes.
- Test Supa-AI: 112 bytes REJECT - "A command-line interface (CLI) tool that collects GitHub (GH) and Docker Hub (DH) feedback into a single report."
- After special prompt "Do not expand abbreviations, max 90 bytes, 1 sentence": 91 bytes still REJECT - "A simple CLI tool that collects GitHub issues and Docker Hub comments into a single report." - still expands GH/DH, adds "A simple", topics not 6.
- Decision: keep Supa-AI for long overview / BM chat only, not for short description. Candidates now 3: qwen2.5:7b, hermes3:8b, qwen2.5:3b.
- Manifest push: GH PATCH 200, GH TOPICS 200, DH PATCH 200. Overview 1-to-1 README 2512 bytes max 25000. DH category still manual: Developer Tools.
- Wrapper ./issues: manifest branch added, pass through to app.cli, no longer falls back to fetch.

## 15/12/2026 14:35:00 MYT (Tuesday) - Build 1.1.0 FAILED, COPY config.yaml vs .dockerignore Conflict
- Build: ./scripts/dev.sh install, IMAGE gh-dh-issues:1.1.0, FAILED at step 5/6 COPY config.yaml /app/config.yaml, error "/config.yaml: not found".
- Root cause: config.yaml EXISTS on host (1056 bytes), but .dockerignore excludes config.yaml, so Docker build context does not see it.
- .dockerignore is CORRECT: it must exclude config.yaml so GH/DH tokens are never baked into DH public image.
- Dockerfile is WRONG: line COPY config.yaml /app/config.yaml is dangerous, if it succeeded token would leak into DH image. Fix pending: remove COPY config.yaml line from Dockerfile, rely on runtime volume mount only.
- Wrapper ./issues already mounts config.yaml at runtime: -v "$ROOT/config.yaml:/app/config.yaml:ro" for list/fetch/health/status, rw for account add. So removing COPY line does not break runtime.
- Separate finding, NOT fixed yet: ./issues wrapper still pins image gh-dh-issues:1.0.0 in 5 docker run places, not bumped to 1.1.0. Bump pending after Dockerfile fix.
- Decision: do NOT remove config.yaml from .dockerignore. Do NOT fix Dockerfile and issues tag in same step. Notes first, fix after.

## 15/12/2026 14:50:00 MYT (Tuesday) - Dockerfile Fixed, COPY config.yaml Removed
- Fix: removed line COPY config.yaml /app/config.yaml from Dockerfile. Dockerfile now only COPY requirements.txt + COPY app.
- Reason: .dockerignore correctly excludes config.yaml, COPY line caused build 1.1.0 FAILED and would leak GH/DH tokens into DH public image if it succeeded.
- Runtime unchanged: ./issues wrapper still mounts config.yaml via -v "$ROOT/config.yaml:/app/config.yaml:ro" / rw for account.
- Next pending: ./issues wrapper still pins gh-dh-issues:1.0.0 in 5 places, bump to 1.1.0 next, separate step. Rebuild 1.1.0 after that.

## 15/12/2026 14:55:00 MYT (Tuesday) - issues Wrapper Bump 1.0.0 to 1.1.0
- Fix: ./issues wrapper, 5 docker run places bumped from gh-dh-issues:1.0.0 to gh-dh-issues:1.1.0.
- Places: health/status, account add rw, account other, list, fetch/report. Manifest branch unchanged, still host python3 -m app.cli, no Docker image pin.
- Next: rebuild Docker 1.1.0 with fixed Dockerfile, then commit Dockerfile + issues + notes, then push DH 1.1.0.

## 15/12/2026 15:05:00 MYT (Tuesday) - Build 1.1.0 PASS After Dockerfile Fix
- Build: ./scripts/dev.sh install, IMAGE gh-dh-issues:1.1.0, BUILD DONE 5/5 steps, no COPY config.yaml error.
- Test CLI: LIST OK GH 12 repos DH 13 repos, ACCOUNT LIST OK token length only GH 40 DH 36, HEALTH OK STATUS HEALTHY GH 12 DH 13.
- Image tags local: gh-dh-issues:1.1.0 + gh-dh-issues:latest. DH push pending, GH push + tag 1.1.0 pending.

## 15/12/2026 15:15:00 MYT (Tuesday) - DH Push 1.1.0 DONE, GH Push Pending
- DH push: docker push xchaix74/gh-dh-issues:1.1.0 + latest, both digest sha256:9dab048601d01c79dfc604b0680573ba60562c97ad8b9f45c40bb16c4ad6e84e, size 856.
- GH push + tag 1.1.0 NOT DONE yet. DH category manual Developer Tools NOT DONE yet.
- v1.1.0 NOT closed yet. Remaining: GH push + tag, DH category manual, audience decision note, No.2 dedup, No.3 status, No.4 export + search, manifest.py dead code fix.

## 15/12/2026 15:25:00 MYT (Tuesday) - GH Push + Tag 1.1.0 DONE
- GH push: git push origin main, f0eb27b..35be89c main -> main, 33 objects.
- GH tag: git tag 1.1.0, git push origin 1.1.0, new tag 1.1.0 -> 1.1.0.
- DH + GH both DONE for 1.1.0 code + image.
- Remaining for 1.1.0 close: DH category manual Developer Tools, audience decision note in PRODUCT-DESCRIPTION, No.2 dedup, No.3 status, No.4 export + search, manifest.py dead code fix.

## 15/12/2026 15:35:00 MYT (Tuesday) - Audience Decision Recorded
- Audience decision recorded in PRODUCT-DESCRIPTION: single user owner only, via PuTTY / SSH, on-demand.
- Mode: CLI only for v1.1.0, run finish die, no daemon, no HA. HA / Sablier not used by this app. LCW handles HTTP serving to internet if needed.
- Token safety follows single-user rule: config.yaml on host, runtime mount only, never baked into image, never committed.

## 15/12/2026 15:45:00 MYT (Tuesday) - Design No.2 Dedup, No.3 Status, No.4 Export + Search Recorded
- Design recorded in PRODUCT-DESCRIPTION. No.2 dedup key = repo + normalized title + normalized body, keep earliest, show x N, Total = groups.
- No.3 status planned / doing / done, default planned, persists across fetch, fetch must NOT reset.
- No.4 export .md + .json + .csv same timestamp, CLI --label + --search for list / fetch.
- Order: No.2 first, then No.3, then No.4. One feature one commit.

## 15/12/2026 15:55:00 MYT (Tuesday) - No.2 Dedup DONE, Test PASS
- app/report.py: dedup group same feedback into 1, key = repo + normalized title + normalized body.
- Report header Total = groups, Raw = items. Group count > 1 shows [xN same feedback] + also seen list.
- Fix 1: main = earliest datetime, not first in sort order. Test 1 bug: main was DH 11:00, fixed to GH 10:00.
- Fix 2: also seen excludes main by identity. Test 2 bug: also seen showed main itself, fixed to DH 11:00.
- Test fake 3 items: result Total 2 groups, Raw 3, main GH 10:00, also seen DH 11:00. PASS.

## 15/12/2026 16:05:00 MYT (Tuesday) - No.3 Status Detail Design Recorded
- Status file output/status.json, key = dedup key, value = status + updated datetime.
- Values planned / doing / done only, default planned, fetch must NOT reset.
- build_report reads status.json, shows [status: X] per group.
- CLI status list + status set --repo --title --status.
- Status file is runtime data, local only, NOT committed, same rule as config.yaml.

## 15/12/2026 16:15:00 MYT (Tuesday) - No.3 Status DONE, Test PASS
- New app/status.py: load / save status.json, valid planned / doing / done, key = dedup key.
- app/report.py: build_report reads status.json, shows [status: X] per group.
- app/cli.py: status list + status set --repo --title --body --status.
- Test: planned -> doing -> done persists across rebuild, CLI list / set PASS.
- Fix: duplicate health parser removed. Breaking: status no longer alias for health.
- Cleanup: fake status.json + 3 fake feedback test files removed.

## 15/12/2026 16:25:00 MYT (Tuesday) - No.4 Export + Search Design Recorded
- Export: fetch writes .md + .json + .csv same timestamp. JSON = groups with dedup count + status + all links. CSV = one row per group.
- Search: CLI fetch / list add --label (kind substring) + --search (title + body substring, case-insensitive).
- Filter applies BEFORE dedup, Total groups follows filtered result.
- JSON / CSV are runtime output in output/, NOT committed.

## 15/12/2026 16:35:00 MYT (Tuesday) - No.4 Export + Search DONE, Test PASS
- app/report.py: build_report writes .md + .json + .csv same timestamp, JSON groups with count + status + also_seen, CSV one row per group.
- app/cli.py: fetch --label + --search filter before dedup, list --search filters repo name.
- Test fake 2 items: JSON / CSV correct, SEARCH / LABEL filter correct. PASS.
- Fix: list --search now wired, was args only.
- Cleanup: test files feedback-20261215-075455.md/.json/.csv removed.

## 15/12/2026 16:45:00 MYT (Tuesday) - Manifest Dead Code Fix DONE, Test PASS
- app/manifest.py: removed 4 dead lines after return in _parse_github_remote, m undefined.
- Test: GH URL -> ('xchaix74', 'gh-dh-issues'), non-GH -> ('', ''). PASS.

## 15/12/2026 16:55:00 MYT (Tuesday) - 1.1.0 Rebuild + DH Push + Tag Move DONE
- Rebuild ./scripts/dev.sh install PASS, image 799135eaf203, list GH 12 DH 13 OK, health HEALTHY.
- DH push 1.1.0 + latest, digest sha256:2a2d6f51261e74fa9388952ec460da4a17d320569e36f87de3f56f82943dfa1b size 856.
- GH tag 1.1.0 moved from 35be89c to 5198f72 HEAD, includes No.2 + No.3 + No.4 + manifest fix.
- Remaining: DH category manual Developer Tools in DH web only.

## 15/12/2026 17:10:00 MYT (Tuesday) - README Updated to 1.1.0
- README: added v1.1.0 Dedup, Status, Export, Search. Commands added fetch --label / --search, list --search, status list / set.
- README Docker Hub image changed 1.0.0 to 1.1.0.
- Reason: DH overview still showed old 1.0.0 README. Next: manifest build + push.

## 15/12/2026 17:25:00 MYT (Tuesday) - Manifest Build + Push 1.1.0 Overview DONE
- Manifest build PICKED qwen2.5:7b 67 bytes. Dry-run Overview 3467 bytes, VALIDATION OK.
- Manifest push: GH PATCH 200, GH TOPICS 200, DH PATCH 200. DONE.
- GH + DH now show README 1.1.0 overview with Dedup + Status + Export + Search.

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

## 15/12/2026 - v1.1.1 Era 111 Complete: BUG-01 to BUG-12 ALL FIXED + Tested + Committed
- BUG-01 report sort uses parsed datetime, not DD/MM/YYYY string sort. Code 5a7bc7a, docs ef8c810.
- BUG-02 DH JWT cache is dict keyed by username, not one global token. Code 2fe1cd9, docs d22a968.
- BUG-03 GH + DH comment pagination, 250 comments 3 pages, was 1 page only above 100 cut. GH 19b364c, DH 8dd021f, docs b17a724.
- BUG-04 manifest push --account C--B--A, pick account, else first in block, else legacy. Code 1b2a3c2, docs f24ca53.
- BUG-05 dead manifest functions build_manifest_with_llm, check_llm_gate, overview_for_push deleted, 111 lines removed. Code e75727b, docs a2e4911.
- BUG-06 fetch --all + report --format deleted, list --label wired to GH repo topics. Code 6f4fe1e, docs 74ab47d.
- BUG-07 wrapper passes --label / --search to list and fetch, not to report. Code 28c27d9, docs e5a18a9.
- BUG-08 template dead keys tarik, output.format/susun_ikut/nama_fail/simpan_ayat_asal, cli.* deleted, version 1.1.1. Template ee79ae1, example 0308129, docs fb38a75.
- BUG-09 health Check 4 loops all accounts, remove break after first account. Code 60ba75c, docs 7dc35d2.
- BUG-10 template + example llm block added: model qwen2.5:7b, candidates qwen2.5:7b + hermes3:8b + qwen2.5:3b, winner highest score 100 - bytes + 10 capital + 5 period. Template ee79ae1, example 0308129, docs fb38a75.
- BUG-11 collect_all prints GH/DH ERROR per repo + Failed repos summary, no longer silent. Code b7fb4f9, docs f24ca53.
- BUG-12 status set --body required, empty body rejected, no key collision. Code 48ca83a, docs cb2985e.
- Owner decisions kept: BUG-04 C--B--A, BUG-06 follow nota, BUG-12 follow nota Option A, template version 111 = 1.1.1, real config candidates qwen2.5:7b + hermes3:8b + qwen2.5:3b.
- Scoring truth: code picks manifest winner by byte-length score, NOT keyword matrix. Keyword matrix is NOT in code. If owner wants keyword matrix, open as new bug, not part of Era 111.
- Real config.yaml NOT touched by any bugfix. Untracked backup zip gh-dh-issues-backup-20261215_141715.zip remains in repo folder, not committed.
- Next pending: bump image tag to 1.1.1, rebuild Docker 1.1.1, push DH 1.1.1. Then tag v1.1.1 moves only after rebuild + push verified.

## 16/12/2026 00:55:00 MYT (Wednesday) - Era 120-A Self-Upload PASS
- Added app/upload.py (114 lines): git push origin main to GH + docker push xchaix74/dhgh-mgr:1.1.0 + :latest to DH, host-only, --dry-run, --source gh/dh/all, --skip-git, --skip-docker.
- Wired app/cli.py: upload parser + dispatch to upload module.
- Wired dhgh-mgr wrapper: upload branch runs python3 -m app.cli on host, not inside Docker.
- Fix found in live run: local image dhgh-mgr:1.1.0 must be tagged to xchaix74/dhgh-mgr:1.1.0 + :latest before push, else upload stops with local image not found.
- Live run PASS: GH ebd1b72..3c80b80 main -> main, DH 1.1.0 digest sha256:fc20d872254b, DONE - upload OK.
- Verify PASS: git status clean except untracked handover + zip, list DH shows dhgh-mgr updated 16/12/2026 00:44:20 MYT, health HEALTHY.

## 16/12/2026 01:10:00 MYT (Wednesday) - Era 120-A Version Bump 1.1.0 to 1.1.1 PASS
- Problem found by owner: image rebuilt as 1.1.0 but bug-repair era is 1.1.1, label did not match content.
- Fixed 7 live files only, exact word 1.1.0 to 1.1.1, 22 places: Dockerfile LABEL, scripts/dev.sh IMAGE_TAG, dhgh-mgr wrapper 6x, app/cli.py 7x print, app/upload.py 3x, gh_client + dh_client User-Agent.
- History files NOT touched: FEATURES.md, BUGS-0-110.md, template comments about v1.1.0 stay as history.
- Rebuilt image dhgh-mgr:1.1.1 ID d9fde0d75ab7, tagged xchaix74/dhgh-mgr:1.1.1 + :latest.
- Commit 3f042c4, 8 files incl CHANGELOG, 30 insertions, 22 deletions.
- Live upload PASS: GH 3c80b80..3f042c4, DH 1.1.1 digest sha256:d9fde0d75ab7, DONE - upload OK.
- DH pull count for dhgh-mgr rose 0 to 38 after first 1.1.0 push, proof image reached DH.

## 25/12/2026 - v1.2.0 CRUD complete
- Added register command: create GH and DH repo via API if missing, existing repo is OK, --dry-run and --private supported.
- Added delete command: check-only without --yes, --name required exact.
- Manifest push root now follows the manifest file, so any Lazy Collections project frontpage can be pushed from anywhere.
- Fixed DH comments: DH removed the comments endpoint (404 HTML), now reported as no comments available, not a failure, HTML no longer dumped.
- Fixed wrapper: --help shows usage, unknown arg exits 2 instead of running fetch.
- First real use: codeblock frontpage pushed to GH and DH, register and delete check tested on codeblock.

## 25/12/2026 - v1.2.1 frontpage complete with categories
- Manifest now supports shared.categories, validated against the 16 real DH category slugs, max 3.
- Manifest push sends categories to DH and verifies description, categories and overview bytes after push.
- dhgh-mgr frontpage rewritten: CRUD description, 12 topics, 3 categories, discussions on.
- AI assisted rule recorded in FEATURES.md: Ollama with fallback models, offload after use.
- DH categories set for real via Playwright web UI (app/webcat.py): DH API PATCH ignores categories, verified by API read-back.
- New commands: web-login (save DH web session) and categories --repo NAME --set slug1,slug2.
- Manifest push auto-fixes DH categories via web UI when API verify shows a mismatch.
- Upload is generic: version read from Dockerfile LABEL (both version= and org.opencontainers.image.version=), wrapper keeps caller cwd so any project can upload itself.
- One frontpage.json, two different frontpages: shared is default, github/dockerhub blocks override description, homepage, overview_file per source. Legacy *_from pointers removed. Validate per source limits.
- docs/DOCKERHUB.md added as DH overview, README stays GH overview.
