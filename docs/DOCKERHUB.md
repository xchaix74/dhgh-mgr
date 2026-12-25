# dhgh-mgr

CRUD manager for GitHub and Docker Hub repos: register, frontpage, feedback, delete. CLI.

Part of Lazy Collections. License GFGF @ 2GF: I got free, I give free.

## Pull

docker pull xchaix74/dhgh-mgr:1.2.1
docker pull xchaix74/dhgh-mgr:latest

Tags: 1.2.1 is the current release, latest follows it.

## What it does

- Register: create the repo on GitHub and Docker Hub if missing, check only with --dry-run.
- Frontpage: one docs/frontpage.json per project, two different frontpages. shared is the default, github and dockerhub blocks override description, homepage and overview file per source. Topics go to GitHub, categories go to Docker Hub.
- Categories: Docker Hub API ignores categories on PATCH, so dhgh-mgr sets them through the web UI with Playwright and verifies by API read-back. Max 3, validated against the 16 real Docker Hub slugs.
- Feedback: fetch GitHub issues and Docker Hub comments into one numbered Markdown report, with dedup and planned / doing / done status.
- Upload: a project uploads itself, version read from its Dockerfile LABEL, git push to GitHub and docker push to Docker Hub.
- Delete: check first, real delete only with --yes.

## Commands

./dhgh-mgr register --root /path/to/project --dry-run
./dhgh-mgr manifest push --file docs/frontpage.json
./dhgh-mgr categories --repo NAME --set developer-tools,api-management
./dhgh-mgr web-login
./dhgh-mgr upload --dry-run
./dhgh-mgr delete --name NAME
./dhgh-mgr list|fetch|report|health|status|account ...

## Config

config.yaml holds usernames and tokens, never committed. Copy config.yaml-example and fill real values.

## Source

https://github.com/xchaix74/dhgh-mgr
