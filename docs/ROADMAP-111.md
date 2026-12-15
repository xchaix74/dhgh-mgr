# gh-dh-issues - ROADMAP v1.1.1 (Era 111) - Bugs 0-110 Fix Order

# Code in English, chat in BM.
# Era numbers without dots: 110 = v1.1.0, 111 = v1.1.1, 120 = v1.2.0.
# Rule: bugs first. Era 120 is LOCKED until all 12 bugs below are FIXED + tested + committed.
# Rule: one bug = one commit. One file = one paste. Backup before overwrite. Test before commit.
# Rule: tag v1.1.1 moves only after all 12 are FIXED. No tag move after 1 bug.
# Source of truth: docs/BUGS-0-110.md. This roadmap is an index, not a second bug list.
# If roadmap and BUGS-0-110.md disagree, BUGS-0-110.md wins.

## Where we are

- v1.1.0 (110) DONE, tag 1b839e7, pushed to origin/main.
- v1.1.1 (111) IN PROGRESS. Goal: same features as 1.1.0, but truthful output, truthful token, no silent loss, no silent ignore.
- No new features in 111. No Recompose, no Overview LLM, no Web API. Those are Era 120, locked.

## Fix order - Batch A first, then B, then C decisions, then D

### Batch A - Output + token truth, do first

| # | Bug | File | Status | Commit |
| --- | --- | --- | --- | --- |
| 1 | BUG-01 report sort string DD/MM/YYYY wrong chronology | app/report.py | FIXED | 5a7bc7a |
| 2 | BUG-02 DH JWT cache one global, wrong for multi-account | app/dh_client.py | OPEN | - |
| 3 | BUG-09 health checks first account only | app/cli.py cmd_health | OPEN | - |
| 4 | BUG-07 wrapper drops --label / --search | issues | OPEN | - |

### Batch B - Silent loss, do second

| # | Bug | File | Status | Commit |
| --- | --- | --- | --- | --- |
| 5 | BUG-03 comments cut silently above 100, GH + DH | app/gh_client.py, app/dh_client.py | OPEN | - |
| 6 | BUG-11 collect_all swallows repo errors, looks empty | app/cli.py collect_all | OPEN | - |

### Batch C - Owner decision BEFORE code, do third

| # | Bug | Decision needed | Status | Commit |
| --- | --- | --- | --- | --- |
| 7 | BUG-04 manifest push legacy token only | A legacy only / B first accounts block / C --account flag | OPEN | - |
| 8 | BUG-06 dead args fetch --all, report --format, list --label | A delete + wire list --label / B wire all three | OPEN | - |
| 9 | BUG-12 status key collides when body empty | A --body required / B interactive pick / C warn only | OPEN | - |

### Batch D - Cleanup, do last

| # | Bug | File | Status | Commit |
| --- | --- | --- | --- | --- |
| 10 | BUG-05 delete dead manifest functions | app/manifest.py | OPEN | - |
| 11 | BUG-08 template keys not read by code | config.yaml-template | OPEN | - |
| 12 | BUG-10 template has no llm block | config.yaml-example | OPEN | - |

## Per-bug close checklist

Each bug is FIXED only when all 4 are true:
- Code fix committed, one commit, one file (or one file per commit for BUG-03).
- Test run with real output, PASS, pasted in chat. No FIXED from chat alone.
- BUGS-0-110.md entry marked FIXED, with commit hash + test date + test output.
- FEATURES.md / README.md updated if behaviour changed. Docs follow code, not before.

## BUG-01 follow-up still open

- Code FIXED, commit 5a7bc7a, test PASS 15/12/2026.
- BUGS-0-110.md BUG-01 marked FIXED. Done.
- FEATURES.md line 33 still says "string sort, NOT parsed datetime sort". Must change to parsed datetime sort.
  Do this as docs follow-up for BUG-01, one commit, before starting BUG-02.
- README.md What it does: check sort line, fix if it says string sort.

## Exit criteria for v1.1.1

- All 12 rows above Status = FIXED, each with commit hash.
- FEATURES.md + README.md match fixed code for every behaviour change.
- CHANGELOG.md + PRODUCT-DESCRIPTION.md append one entry: v1.1.1 bugfix era, list BUG numbers fixed, no new features.
- Docker rebuild + DH push if image changes. Tag v1.1.1 moved only after all tests pass.
- Push origin/main. Zip stays untracked, never committed.

## After v1.1.1 - Era 120 unlock

- Only after exit criteria above pass, open docs/PLAN-110-120-120N.md Era 120.
- 120-1 Recompose, 120-2 Overview LLM, 120-3 Web API REST. Each needs owner decision written in plan BEFORE code.
- No Era 120 code before that decision. No Era 120 promise in README / FEATURES before code + test + commit.
