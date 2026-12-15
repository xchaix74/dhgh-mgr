# gh-dh-issues

Docker + Python CLI that collects GH and Docker Hub user feedback into one numbered report for an AI team.

## What it does

- Fetches GH issues + issue comments + PR comments per repo.
- Fetches Docker Hub repo info + repo comments per repo.
- Builds one Markdown report, sorted by Account then GH DH then repo then datetime.
- Items are numbered 1 to N. Original user wording is kept.
- Datetime output is human-readable: DD MM YYYY HH MM SS MYT Day.
- v1.1.0 Dedup: same feedback grouped into 1. Key = repo + normalized title + normalized body. Keep earliest datetime as main. Shows [xN same feedback] + also seen list.
- v1.1.0 Status: each group has status planned / doing / done. Default planned. Fetch does NOT reset status.
- v1.1.0 Export: fetch writes .md + .json + .csv same timestamp. JSON = groups with dedup count + status + all links. CSV = one row per group.
- v1.1.0 Search: fetch --label filters by kind, --search filters title + body. List --search filters repo name.

## Quick start

cp config.yaml-example config.yaml
Edit config.yaml, replace EXAMPLE values with real tokens.
Never commit config.yaml. It is in .gitignore.

./scripts/dev.sh install
./issues health
./issues fetch --all
./issues fetch -s dh -r breeze-tts -m dec -y 2026
./issues list

## Commands

./issues fetch --all
./issues fetch -s gh --all
./issues fetch -s dh -r breeze-tts -m dec -y 2026
./issues fetch -s gh -m july -y 2026 --tz +8
./issues fetch --all -a account-name
./issues fetch --all --label issue
./issues fetch --all --search malay
./issues list -s gh
./issues list -s dh -a account-name
./issues list --search piper
./issues health
./issues status list
./issues status set --repo xchaix74/piper --title "Add Malay voice" --body "Need Malay voice" --status doing
./issues account list
./issues account add -s gh --name name --token token
./issues account remove -s gh --name name

## Config files

config.yaml - Real config, real tokens - DO NOT COMMIT, in .gitignore
config.yaml-template - Blank form, PASTE placeholders - SAFE TO COMMIT
config.yaml-example - Filled mockup, ExampleMockup fake tokens - SAFE TO COMMIT

Copy example or template to config.yaml, then fill real tokens in config.yaml only.

## Multi-account

./issues account add -s gh --name second-account
./issues account add -s dh --name second-account
./issues account list
./issues fetch --all

Report groups by Account then GH DH then repo then datetime.

## Health and Status

./issues health

Checks: config exists, token presence plus length only, output folder writable, GH API reachable plus repo count, DH API reachable plus repo count. Token values are never printed.

./issues status list
./issues status set --repo <repo> --title <title> --body <body> --status <planned|doing|done>

Status is stored in output/status.json, separate from report. Fetch does NOT reset status.

## Dev.sh and CG

./scripts/dev.sh install decides CG_AVAILABLE once at start and locks it.
If CG is healthy, best-effort pre-fetch via tools/cg-fetch.py.
If CG is down or tool missing, fall back to internet. Build passes in both cases.
dev.sh does: capture old image, build, prune dangling plus builder, test list plus account list plus health.

## Docker Hub

Image: xchaix74/gh-dh-issues:1.1.0 and xchaix74/gh-dh-issues:latest
docker pull xchaix74/gh-dh-issues:1.1.0

## Docs

docs/PRODUCT-DESCRIPTION.md
docs/CHANGELOG.md

## License

GFGF at 2GF - I got free, I give free. See LICENSE.
