# dhgh-mgr

Docker + Python CLI that collects GH and Docker Hub user feedback into one numbered report for an AI team.

## What it does

- Fetches GH issues + issue comments per repo. PRs are skipped. PR comments are NOT fetched. Discussions are NOT fetched.
- Fetches Docker Hub repo info + repo comments per repo.
- Builds one Markdown report, sorted by Account then GH DH then repo then datetime.
- Items are numbered 1 to N. Original user wording is kept.
- Datetime output is human-readable: DD/MM/YYYY HH:MM:SS MYT (Day).
- v1.1.0 Dedup: same feedback grouped into 1. Key = repo + normalized title + normalized body. Keep earliest datetime as main. Shows [xN same feedback] + also seen list.
- v1.1.0 Status: each group has status planned / doing / done. Default planned. Fetch does NOT reset status.
- v1.1.0 Export: fetch writes .md + .json + .csv same timestamp. JSON = groups with dedup count + status + all links + account + body. CSV = one row per group, columns nombor, datetime, source, repo, kind, author, title, count, status, url. CSV has NO account column and NO body column.
- v1.1.0 Search: fetch --label filters by kind, --search filters title + body. List --search filters repo name. These two flags work via ./issues wrapper too for fetch + list. Fixed in v1.1.1 BUG-07, commit 28c27d9. Report does NOT take them, report parser has no those flags.

## Quick start

cp config.yaml-example config.yaml
Edit config.yaml, replace EXAMPLE values with real tokens.
Never commit config.yaml. It is in .gitignore.

./scripts/dev.sh install
./issues health
./issues fetch
./issues fetch -s dh -r breeze-tts -m dec -y 2026
./issues list

## Commands

./issues fetch
./issues fetch -s gh
./issues fetch -s dh -r breeze-tts -m dec -y 2026
./issues fetch -s gh -m july -y 2026 --tz +8
./issues fetch -a account-name
./issues list -s gh
./issues list -s dh -a account-name
./issues health
./issues status list
./issues status set --repo xchaix74/piper --title "Add Malay voice" --body "Need Malay voice" --status doing
./issues account list
./issues account add -s gh --name name --token token
./issues account remove -s gh --name name

## Commands that need direct CLI, not ./issues wrapper

The ./issues wrapper passes -s / -m / -y / --tz / -r / -a / --label / --search for fetch and list. It does NOT pass --format. Report does NOT take --label / --search.

python -m app.cli fetch --label issue --search malay
python -m app.cli fetch --search malay
python -m app.cli list --search piper
python -m app.cli report

Notes: fetch --all + report --format DELETED in v1.1.1 BUG-06, commit 6f4fe1e, parser errors if passed. list --label filters GH repos by topics. report is an alias of fetch, always MD + JSON + CSV.

## Config files

config.yaml - Real config, real tokens - DO NOT COMMIT, in .gitignore
config.yaml-template - Blank form, PASTE placeholders - SAFE TO COMMIT
config.yaml-example - Filled mockup, ExampleMockup fake tokens - SAFE TO COMMIT

Copy example or template to config.yaml, then fill real tokens in config.yaml only.

Config keys code actually reads: user.*, github.enabled/token/api_base/max_repo/max_issue_per_repo, dockerhub.enabled/token/api_base/max_repo, output.folder/nombor_mula, accounts.*.name/token, llm.*.
Template/example v1.1.1 BUG-08 + BUG-10, commits ee79ae1 + 0308129: dead keys tarik, output.format/susun_ikut/nama_fail/simpan_ayat_asal, cli.* DELETED, version 1.1.1, llm block ADDED with 3 candidates. Only keys listed in template are read by code.

## Multi-account

./issues account add -s gh --name second-account
./issues account add -s dh --name second-account
./issues account list
./issues fetch

Report groups by Account then GH DH then repo then datetime.

## Health and Status

./issues health

Checks: config exists, token presence plus length only, output folder writable, GH API reachable plus repo count, DH API reachable plus repo count. Token values are never printed.
Limit: health only checks the FIRST account per source. Second account API is NOT health-checked.

./issues status list
./issues status set --repo <repo> --title <title> --body <body> --status <planned|doing|done>

Status is stored in output/status.json, separate from report. Fetch does NOT reset status.
Status is NOT a health alias. health checks config + tokens + API. status tracks feedback group planned / doing / done.

## CRUD: register and delete

./dhgh-mgr register --root /path/to/project --dry-run
./dhgh-mgr register --root /path/to/project
./dhgh-mgr delete --name NAME
./dhgh-mgr delete --name NAME --yes

Register creates the GH and DH repo if missing, existing repo is OK. Name defaults to git remote or folder name, description from docs/frontpage.json. Delete is check-only without --yes, --name is required exact, no guessing. Together with list/fetch (read) and manifest push (update), CRUD is complete.

## Manifest build and push

python -m app.cli manifest build --file docs/frontpage.json
python -m app.cli manifest push --source all --file docs/frontpage.json
python -m app.cli manifest push --source all --file docs/frontpage.json --dry-run

Build uses build_manifest_multi only: try each LLM candidate, score shortest + cleanest, release VRAM after each candidate. No regex fallback.
Push validates description max 100 bytes DH / 350 chars GH, topics max 20, overview max 25000 bytes, then PATCH GH description + homepage + flags + topics, PATCH DH description + overview.
DH category is manual in DH web: Add a category -> Developer Tools. API cannot set it.
If README is over 25000 bytes, push fails validation. Overview LLM summary is v1.2 work, not in 1.1.0.

## Dev.sh and CG

./scripts/dev.sh install decides CG_AVAILABLE once at start and locks it.
If CG is healthy, best-effort pre-fetch via tools/cg-fetch.py.
If CG is down or tool missing, fall back to internet. Build passes in both cases.
dev.sh does: capture old image, build, prune dangling plus builder, test list plus account list plus health.

## Docker Hub

Image: xchaix74/dhgh-mgr:1.2.0 and xchaix74/dhgh-mgr:latest
docker pull xchaix74/dhgh-mgr:1.2.0

## Docs

FEATURES.md
docs/PRODUCT-DESCRIPTION.md
docs/CHANGELOG.md

FEATURES.md is truth by code. If README and FEATURES.md disagree, FEATURES.md wins until README is fixed.

## License

GFGF at 2GF - I got free, I give free. See LICENSE.
