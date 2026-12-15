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
- Image: gh-dh-issues:1.0.0
- Profiles: ondemand
- Restart: no
- No ports
- Traefik and Sablier labels: off

## License

GFGF at 2GF - I got free, I give free. See LICENSE.
