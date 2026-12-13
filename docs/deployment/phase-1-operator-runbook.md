# Phase 1 operator runbook: trusted artifact install, preflight and smoke test

Date: 2026-12-13. Design: [phase-1-artifact-preflight-design.md](phase-1-artifact-preflight-design.md).

Status: **written and rehearsed locally only** (G3). The local rehearsal used a scratch clone on macOS with Python 3.14.2. **Not yet run:** creating or pushing the real tag (G5, G6), any server step (G7, G8), and Python 3.12 verification (deferred to G8). Each section names its gate; run nothing before that gate is approved.

Placeholders: `$REPO` (production checkout), `$LOCAL_REPO` (workstation checkout), `$VENV` (the service virtual environment, as named in `systemctl cat germ-lab.service`), `<deploy-user>`, `<server-public-ip>`, `<public-domain>`.

## The three tools

Run them from `backend/` with the service virtual environment.

| Tool | Command | Writes | Exit codes |
|---|---|---|---|
| Installer | `"$VENV/bin/python" -m deployment.install_artifacts --source-ref REF \| --source-dir DIR [--dry-run]` | Only the artifact target and its own staging folder | 0 installed or already verified · 1 refused or failed (target unchanged) · 2 usage or environment problem |
| Preflight | `"$VENV/bin/python" -m deployment.preflight [--env-file PATH] [--full]` | Nothing | 0 no blocking failure (warnings allowed) · 1 blocked |
| Smoke | `"$VENV/bin/python" -m deployment.smoke BASE_URL --mode direct\|public [--content] [--timeout S]` | Nothing (GET only, no user text) | 0 every planned check passed · 1 any failure · 2 bad arguments |

**`--full` is recommended for every release.** It runs `research.anomalies --check`, about 3 s and 135 MB on the server.

Every log line is `key=value` and ends with `run_id=<32 hex>`. The smoke test sends the same ID as `X-Request-ID`, so its requests can be found in the journal. The repository path is shown as `$REPO`; environment values are never printed.

### Reading the results

| Preflight line | Meaning | Action |
|---|---|---|
| `P2 FAIL … ABSENT` | Benchmark not installed | Install it (section G8.3 or the fallback) |
| `P2 FAIL … INCOMPLETE / CORRUPTED / UNEXPECTED` | A copy exists but is not the trusted artifact (includes a self-consistent altered copy) | Stop. Report it. The installer never replaces an existing directory; removal is a reviewed manual step |
| `P1 FAIL` | Tracked change, or an untracked file in a pinned research folder | Stop; review `git status` |
| `P3 FAIL` | Generator code no longer matches the frozen artifact | Stop; a code/artifact mismatch |
| `P4 FAIL` | The runtime loader serves a manifest other than the anchor's | Stop; treat as tampering |
| `P6 FAIL` | History enabled or invalid in the effective environment | Stop; History must stay disabled |
| `P7 WARN` | Leftover `.v1.staging-*` folder from an interrupted install | Not blocking; remove it after review |
| `P8 WARN` | `.env` readable by group or others | Not blocking (Decision 3); 0600 recommended |
| `P9 NOT_RUN` | `--full` not requested | Not a pass; rerun with `--full` before a release |

---

## G5: create the artifact tag on the workstation (not yet approved)

The tag is a **distribution reference only**. The installer trusts nothing in it except bytes that match the anchor at the deployed HEAD.

Working directory: `$LOCAL_REPO`, on an up-to-date `main`.

```bash
cd "$LOCAL_REPO"
git status --short; git rev-parse HEAD
git rev-parse -q --verify refs/tags/research-artifact/anomaly-benchmark/v1 && echo "STOP: tag exists" || echo "tag absent"
cd backend && ../.venv/bin/python -m deployment.preflight; cd ..     # the local copy must be VERIFIED (P2 PASS)
V1=backend/research/data/anomaly_benchmark/v1
TREE=$(for n in configurations.json labels.json manifest.json observations.json; do
  printf '100644 blob %s\t%s\n' "$(git hash-object -w "$V1/$n")" "$n"; done | git mktree)
COMMIT=$(git commit-tree "$TREE" -m "Anomaly benchmark v1 (synthetic; verified against docs/surveillance/phase-5.4/manifest.json)")
git tag -a research-artifact/anomaly-benchmark/v1 "$COMMIT" -m "Anomaly benchmark v1; anchor manifest sha256 cbcdf7a0ff27b833"
git ls-tree refs/tags/research-artifact/anomaly-benchmark/v1          # four 100644 blobs at the tree root
git status --short                                                    # unchanged: no index, branch or .gitignore change
```

Then verify the tag in a throwaway clone before pushing (no remote, so nothing can be pushed from it):

```bash
WORK=$(mktemp -d); git clone -q --no-hardlinks "$LOCAL_REPO" "$WORK/c"; git -C "$WORK/c" remote remove origin
cd "$WORK/c/backend"
"$LOCAL_REPO/.venv/bin/python" -m deployment.install_artifacts --source-ref refs/tags/research-artifact/anomaly-benchmark/v1
"$LOCAL_REPO/.venv/bin/python" -m deployment.preflight --full          # expect exit 0
cd / && rm -rf -- "$WORK"
```

## G6: push the tag (not yet approved)

```bash
git push origin refs/tags/research-artifact/anomaly-benchmark/v1
git ls-remote --tags origin research-artifact/anomaly-benchmark/v1
```

The pushed content is the synthetic benchmark (inventory: safe to publish). Never force-push or move this tag; a new benchmark version gets a new tag.

---

## G7: update the server checkout (not yet approved)

Working directory: `$REPO`, as `<deploy-user>`. No restart: the running app imports none of the new files.

```bash
cd "$REPO"
git status --short                                   # must be empty
git rev-parse HEAD > ~/germ-lab-previous-release
git fetch origin main && git log --oneline HEAD..origin/main
git pull --ff-only origin main
git fetch origin tag research-artifact/anomaly-benchmark/v1
git ls-tree refs/tags/research-artifact/anomaly-benchmark/v1
```

## G8: server checks and rehearsal (not yet approved)

### G8.1 Preflight on the live checkout (read-only)

```bash
cd "$REPO/backend"
"$VENV/bin/python" --version                          # Python 3.12 verification happens here, not locally
"$VENV/bin/python" -m deployment.preflight --env-file .env --full; echo "preflight-exit=$?"
```

Expected: P1-P7 and P9 PASS, P8 PASS or WARN, `status=PASS`, exit 0.

### G8.2 Installer against the existing production copy (no change expected)

```bash
"$VENV/bin/python" -m deployment.install_artifacts --source-ref refs/tags/research-artifact/anomaly-benchmark/v1 --dry-run; echo "exit=$?"
```

Expected: `status=already_verified action=none`, exit 0. The production copy is never touched.

### G8.3 Smoke test in both modes

```bash
"$VENV/bin/python" -m deployment.smoke http://127.0.0.1:8000 --mode direct --content; echo "direct-exit=$?"
"$VENV/bin/python" -m deployment.smoke http://<public-domain> --mode public --content; echo "public-exit=$?"
```

Expected: `passed=15 total=15 planned=15` and exit 0 for both. In direct mode, History is `backend 200 status=disabled`. In public mode it is `proxy 403`; a `200` there fails, because it means the Nginx rule is gone. A public run from the server is a **server-originated domain test**. External browser acceptance stays **BLOCKED** by the ICP filing restriction.

### G8.4 Fresh-install rehearsal in `/tmp` (production untouched)

```bash
WORK=$(mktemp -d /tmp/germlab-phase1.XXXXXX)
git clone -q --no-hardlinks "$REPO" "$WORK/c" && git -C "$WORK/c" remote remove origin
git -C "$WORK/c" ls-tree refs/tags/research-artifact/anomaly-benchmark/v1   # git clone copies tags; expect four blobs
cd "$WORK/c/backend"
"$VENV/bin/python" -m deployment.preflight; echo "before-exit=$?"                      # expect 1 (ABSENT)
"$VENV/bin/python" -m deployment.install_artifacts --source-ref refs/tags/research-artifact/anomaly-benchmark/v1; echo "install-exit=$?"
"$VENV/bin/python" -m deployment.install_artifacts --source-ref refs/tags/research-artifact/anomaly-benchmark/v1; echo "again-exit=$?"   # already_verified
"$VENV/bin/python" -m deployment.preflight --full; echo "after-exit=$?"                # expect 0
cd / && case "$WORK" in /tmp/germlab-phase1.*) rm -rf -- "$WORK";; esac
```

The tag install on Ubuntu is the platform check that matters: it installs trusted bytes and never regenerates.

### Fallback: verified operator transfer

Use this only if the tag cannot be fetched. On the workstation: `scp -r backend/research/data/anomaly_benchmark/v1 <deploy-user>@<server-public-ip>:/tmp/germlab-artifact-candidate`. On the server:

```bash
cd "$REPO/backend"
"$VENV/bin/python" -m deployment.install_artifacts --source-dir /tmp/germlab-artifact-candidate --dry-run
"$VENV/bin/python" -m deployment.install_artifacts --source-dir /tmp/germlab-artifact-candidate
```

The transferred copy is verified against the anchor before anything is written. Delete the candidate folder afterwards, after checking its path.

---

## Rollback

| Situation | Action |
|---|---|
| New tools misbehave | They are additive and never imported by the app: `git checkout "$(cat ~/germ-lab-previous-release)"` (detached HEAD, no reset), no restart needed |
| Preflight blocks a release | Intended. Fix the cause; there is no override |
| An interrupted install left `.v1.staging-*` | Runtime unaffected; remove it after review, only that folder |
| A fresh install must be undone (only on a newly built server) | Phase 0 rollback: list the directory, remove `v1` after review; restart only if the running service must drop its cached copy |
| The tag must be withdrawn | A separately approved `git push origin :refs/tags/research-artifact/anomaly-benchmark/v1`; installed copies are unaffected |
