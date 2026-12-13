# Phase 1 design: trusted artifact initialization and deployment preflight

Date: 2026-12-13. Status: **design approved 2026-12-13 (gates G1 and G2); decisions recorded in section 11. Implemented and tested locally under G3 (section 12); not committed.** Python 3.12 and production-server verification are deferred to G8. No existing application code, frozen research artifact, `.gitignore`, production configuration or server state was changed. History stays disabled.

Inputs: the [audit](research-artifact-deployment-audit.md), the [inventory](research-artifact-inventory.json), the [proposal](reproducible-deployment-proposal.md) (revised roadmap) and the [Phase 0 runbook](phase-0-recovery-runbook.md) (execution record and acceptance report). Phase 0 is closed as **CONDITIONAL PASS**.

Placeholders follow the public-documentation rule: `$REPO`, `$LOCAL_REPO`, `$VENV`, `<deploy-user>`, `<public-domain>`.

---

## 1. Current-state analysis

### 1.1 What exists

| Concern | Current mechanism | Location |
|---|---|---|
| Trust anchor | `inputs_sha256` in the tracked Phase 5.4 manifest pins the four benchmark files (including the benchmark's own `manifest.json`) and every `backend/research/anomalies/*.py` | `docs/surveillance/phase-5.4/manifest.json` |
| Generation | `freeze()` generates into the fixed `DIRECTORY`; refuses if it exists; not atomic; never verifies | `backend/research/anomalies/freeze.py:22-38` |
| Research verification | `load()` checks generator-source hashes and each file against the benchmark's own `files_sha256`; `--check` rebuilds 94 outputs and compares bytes | `freeze.py:41-48`, `__main__.py:39-57` |
| Runtime verification | `_benchmark_snapshot` checks each file against the benchmark's **own** manifest only; the Git anchor is never read. Successful loads are cached (`lru_cache`), failures are not | `backend/repositories/research_lab_repository.py:30-43` |
| Tracked research outputs | Phase 5.1-5.4 outputs verified against their tracked manifests at load time | `research_lab_repository.py:18-27` |
| History setting | `HISTORY_ENABLED` read from the process environment; uvicorn `--env-file .env` loads the file, and pre-existing variables win | `backend/config.py:130-132`, `README.md:223` |
| History on the public path | Nginx `location ^~ /api/history { return 403; }` (found in Phase 0) | Production Nginx (not in Git) |
| Installation | Manual operator commands (Phase 0 runbook Step 6b, strengthened with `mv -nT`) | Runbook only |
| Preflight | None | — |
| Smoke tests | `smoke_v2.py` and `content_check.py`, written inline in the Phase 0 session, not in the repository | Server evidence folder only |

### 1.2 Gaps Phase 1 must close

1. **No trusted distribution channel.** The only working path was an ad-hoc `scp` from one workstation. A clean clone has no benchmark, and the server cannot regenerate it byte-identically (18 of 7,854 values, 1 ULP, glibc 2.39 x86_64).
2. **No versioning.** Nothing records which artifact versions a given application revision requires, or where to obtain them.
3. **No repeatable installer.** Atomicity, idempotency and no-overwrite were achieved only by careful manual commands.
4. **No preflight.** Missing, incomplete or altered artifacts are found only by users (catalog `partial`, anomaly `503`, a traceback per request).
5. **Scenario 7 is open.** A self-consistent altered benchmark is accepted at runtime. Phase 1 closes it at deploy time; Phase 2 closes it at runtime.
6. **Smoke expectations are not codified.** The direct (`200 disabled`) and public (`403`) History expectations exist only in the Phase 0 record.

### 1.3 Hard constraints carried into the design

- No new or edited file under `backend/research/anomalies/`, `backend/data/surveillance*` or the benchmark directory: they are hashed by the Phase 5.x manifests, so any change breaks `--check`.
- `freeze.py`, the Phase 5.4 anchor and every frozen output stay byte-identical. No placeholder manifests.
- `.gitignore` keeps `backend/research/data/` ignored; no force-adding into `main`.
- The installer **never generates** the benchmark. Regeneration remains a research-workstation operation.
- No new runtime dependency. Server tools use the standard library plus packages already in `requirements.txt` (`python-dotenv`).
- History stays disabled at both layers; nothing in Phase 1 touches Nginx, systemd, firewall, DNS or the frontend.

---

## 2. Proposed architecture

### 2.1 Components

| Component | Responsibility | Input | Output | Writes? |
|---|---|---|---|---|
| **Artifact registry** (`repositories/research_artifact_registry.py`) | Declares each required ignored artifact (id, version, target directory, anchor file, source ref). Reads expected hashes **from the Git anchor**, never from a second copy. Classifies a directory's state. Pure functions; no I/O beyond reads | Repository root, artifact spec, directory | `ArtifactState` (state, per-file results) | No |
| **Installer** (`deployment/install_artifacts.py`) | Obtains candidate bytes from a trusted source, verifies them, stages, renames atomically, verifies again | Spec, source (`--source-ref` or `--source-dir`) | Installed directory or an unchanged system; exit code; stage log | Only the target and its own staging directory |
| **Preflight** (`deployment/preflight.py`) | Read-only gate before a release or restart. Checks Git trust, every registered artifact, generator-source compatibility, the runtime load path, startup data and History | Repository root, optional `--env-file`, optional `--full` | PASS/WARN/FAIL per check; exit code | No |
| **Smoke test** (`deployment/smoke.py`) | Content-level HTTP checks with explicit `direct` and `public` modes; optional anomaly content check | Base URL, mode | PASS/FAIL per check; exit code | No |

Dependency direction: `deployment/*` → `repositories/research_artifact_registry` → standard library. The registry lives under `repositories/` so that Phase 2 can reuse the same anchor logic inside the runtime without importing a deployment tool. Nothing in the running application imports `deployment/`.

### 2.2 Data flow

```mermaid
flowchart TD
    subgraph WS["Research workstation (reference platform)"]
        V1[(trusted v1 bytes<br/>verified vs anchor)] -->|git plumbing,<br/>no index, no .gitignore change| TAG[annotated tag<br/>research-artifact/anomaly-benchmark/v1<br/>orphan commit, 4 files]
    end
    TAG -->|git push tag<br/>separate approval| GH[(GitHub, same remote<br/>as application code)]
    GH -->|git fetch origin tag ...<br/>operator| LREF[local tag in $REPO]
    SCP[verified operator transfer<br/>fallback] --> SDIR[candidate directory]
    subgraph SRV["Deployment server"]
        ANCHOR[docs/surveillance/phase-5.4/manifest.json<br/>tracked, unmodified at HEAD] --> REG[registry: expected hashes]
        LREF --> INST[installer]
        SDIR --> INST
        REG --> INST
        INST -->|verify source → stage → verify →<br/>rename under lock → verify| TGT[(backend/research/data/<br/>anomaly_benchmark/v1)]
        REG --> PRE[preflight, read-only]
        TGT --> PRE
        PRE -->|exit 0 only| GO{release / restart allowed}
        GO --> SVC[germ-lab.service]
        SVC --> SMK[smoke direct: History 200 disabled]
        SVC --> NGX[Nginx] --> SMKP[smoke public: History 403]
    end
```

Trust is established in one place: the **Git-tracked anchor at the deployed HEAD**. The source (tag or transferred directory) is only a carrier; whatever it delivers is accepted only if every byte matches the anchor. A moved tag, a corrupted transfer or a tampered tarball therefore fails closed instead of being trusted.

### 2.3 Artifact states

The registry classifies a target directory into exactly one state. Installer and preflight share this function, so they can never disagree.

| State | Definition | Installer action | Preflight |
|---|---|---|---|
| `ABSENT` | Target path does not exist | Install | FAIL |
| `VERIFIED` | Directory with exactly the expected regular files, each matching the anchor | No-op, exit 0 | PASS |
| `INCOMPLETE` | Exists, but one or more expected files missing (includes an empty directory) | Refuse, change nothing | FAIL |
| `CORRUPTED` | All expected files present, at least one hash differs from the anchor (includes scenario 7, a self-consistent altered manifest) | Refuse, change nothing | FAIL |
| `UNEXPECTED` | Extra files, subdirectories, symlinks, non-regular files, or the target is not a directory. Extra `*.json` would also break `--check`, which globs the directory | Refuse, change nothing | FAIL |
| `UNREADABLE` | Permission or I/O error while reading | Refuse | FAIL |

Anchor-level failures are configuration errors, not artifact states: the anchor is untracked, modified relative to HEAD, unparsable, or does not list exactly the registered file set.

### 2.4 Version management

- The registry is **code in Git**. Each application revision declares the artifact versions it requires and the anchor that pins them. Changing requirements means a reviewed commit.
- Spec for v1 (no hashes duplicated; hashes come from the anchor):

  | Field | v1 value |
  |---|---|
  | `id` | `anomaly-benchmark` |
  | `version` | `v1` |
  | `target` | `backend/research/data/anomaly_benchmark/v1` |
  | `anchor` | `docs/surveillance/phase-5.4/manifest.json`, key `inputs_sha256`, prefix `backend/research/data/anomaly_benchmark/v1/` |
  | `files` | `configurations.json`, `labels.json`, `manifest.json`, `observations.json` |
  | `source_ref` | `refs/tags/research-artifact/anomaly-benchmark/v1` |

- **Immutable versions.** v1 is never replaced, edited or deleted by any tool. A future v2 gets a new directory, a new tag and its own tracked anchor; v1 and v2 can coexist, so rolling application code back never requires touching artifacts.
- **No automatic retention.** Old versions are never removed by tooling; removal is a reviewed manual action.

---

## 3. Distribution strategies compared

| # | Strategy | Trust | Operations | Constraints | Verdict |
|---|---|---|---|---|---|
| 1 | Regenerate on the server (`freeze()`) | Anchor check | Simple | **Not byte-reproducible** on glibc 2.39 x86_64 (Phase 0) | **Rejected** |
| 2 | Verified operator transfer (`scp` of a verified copy) | Anchor check on arrival | Manual, workstation-dependent, not versioned | Worked in Phase 0 | **Fallback** (`--source-dir`) |
| 3 | **Git tag on an orphan commit** holding only the four files, fetched over the existing Git remote | Anchor check; Git object IDs give transport integrity | One `git fetch` per version; installer reads blobs directly, no archive extraction | No `.gitignore` change; nothing added to `main`'s tree; uses the channel the server already uses for code. A public tag publishes synthetic data that the inventory classifies as safe to publish | **Recommended** |
| 4 | GitHub Release asset (tarball) | Anchor check after extraction | Needs `gh` publishing, archive extraction hardening, a second download channel | Release-asset downloads use a different host from `git`, whose reachability from the server is unverified | Not recommended |
| 5 | Track in `main` via `.gitignore` negation | Git | Simplest for clones | Narrows the existing protection (`backend/research/data/` → `backend/research/data/*` plus negation); conflicts with the standing instruction | Not recommended without your explicit decision |
| 6 | Object storage (cloud bucket) | Anchor check | New cloud resource and credentials | Cloud resource change; credentials on the server | Rejected |
| 7 | Git LFS | Git | New tooling on every machine | New dependency and quota | Rejected |

**Why option 3.** It is versioned (the tag name carries the version), it uses an existing authenticated channel, it needs no new dependency or credential, and it never changes the protected ignore rule. Tags are not truly immutable on GitHub, but that does not matter for safety: the installer accepts bytes only if they match the anchor at HEAD, so a moved or replaced tag fails closed. GitHub tag protection is an optional hardening that would be a repository setting change (separate approval).

**How the tag is created (gate G5, not part of the code change).** On the workstation, after verifying the local copy against the anchor, the commit is built with Git plumbing, so no index, branch or ignore rule is touched: `git hash-object -w` for each file, `git mktree` for a four-entry tree (mode `100644`, files at the tree root), `git commit-tree` with no parent, and `git tag -a` with the anchor's manifest hash in the message. The installer is then run against the local tag in a scratch clone before anything is pushed.

**Clones.** `git clone` fetches tags by default, so a fresh clone receives the artifact objects (about 0.8 MB uncompressed). An existing checkout fetches the tag explicitly: `git fetch origin tag research-artifact/anomaly-benchmark/v1`. The installer itself never touches the network.

---

## 4. Recommended implementation strategy

### 4.1 Installer algorithm

```text
1. Resolve repository root; confirm the anchor is tracked and unmodified at HEAD (git ls-files, git diff --quiet HEAD).
2. Read expected {name: sha256} from the anchor; require exactly the registered file set.
3. Classify target.
     VERIFIED            -> log status=already_verified; exit 0 (no write).
     not ABSENT          -> log the state and per-file results; exit 1 (no write).
4. Acquire an exclusive, non-blocking flock on the parent directory fd
   (parent created with mkdir -p semantics only if missing, mode 0755).
   Lock busy -> exit 1 (another installer is running).
5. Re-classify target under the lock (closes the check-then-act race).
6. Read candidate bytes from the source:
     --source-ref: git ls-tree -z <ref>; require exactly the four names, mode 100644, type blob;
                   git cat-file blob <oid> for each.
     --source-dir: require a real directory with exactly the four regular files; no symlinks.
   Verify every candidate against the anchor BEFORE writing anything.
7. Create a unique staging dir next to the target (tempfile.mkdtemp, prefix ".v1.staging-").
   Write files, chmod 0644, fsync each file; chmod 0755 and fsync the staging dir.
8. Re-read and verify the staging copy (classifier must return VERIFIED).
9. Confirm target still absent; os.rename(staging, target); fsync parent.
   (On Linux, rename onto an existing EMPTY directory would silently replace it.
    The lock plus the re-check in this step is what prevents that.)
10. Classify the installed target; must be VERIFIED.
On any failure after step 7: remove only the staging directory this run created; never the target.
--dry-run stops after step 6 and reports what would happen.
```

Properties:
- **Idempotent.** A second run on a verified target exits 0 without writing (file mtimes unchanged).
- **Atomic.** The service sees either no directory or the complete verified directory, never a partial one.
- **No overwrite, no delete.** The installer has no code path that writes into or removes an existing target.
- **Never generates.** The installer does not import `research.anomalies.benchmark` or call `freeze()`; a test enforces this.
- **No restart.** Failed loads are not cached, so the next request picks up a newly installed target; an already-cached verified copy is unaffected.

### 4.2 Preflight checks

| # | Check | FAIL when | Notes |
|---|---|---|---|
| P1 | Git trust | Not a Git checkout; anchor untracked; tracked changes under `docs/surveillance/`, `backend/data/`, `backend/research/anomalies/` or `backend/repositories/` | Records HEAD in the log |
| P2 | Registered artifacts | Any registered artifact not `VERIFIED` | Shares the installer's classifier |
| P3 | Generator-source compatibility | The `backend/research/anomalies/*.py` set or any hash differs from the anchor; `freeze.load()` raises | Detects code that no longer matches the frozen artifact ("incompatible") |
| P4 | Runtime load path | `research_lab_repository.benchmark()` or any tracked artifact key fails to load; benchmark provenance manifest hash differs from the anchor | Uses the service's own loader in a separate process; closes scenario 7 at deploy time |
| P5 | Startup data | Knowledge, registry or model metadata fail the same validation the service runs at start-up | Same function as the `main.py` lifespan |
| P6 | History disabled | Effective `HISTORY_ENABLED` is true | Evaluated like uvicorn: `--env-file` parsed with `python-dotenv`, process environment wins. Values are never printed |
| P7 | Leftover staging | `.v1.staging-*` directories exist | **WARN** only: they do not affect runtime; remove after review |
| P8 | `.env` permissions | File readable by group or others | **WARN** in Phase 1 (current production mode unverified); becomes FAIL if you decide so |
| P9 | `--full` | `python -m research.anomalies --check` fails (subprocess, read-only, about 3 s and 135 MB on the server) | Optional flag; recommended on every release |

Exit codes for all three tools: `0` pass, `1` check or verification failure, `2` usage or configuration error (for example the anchor is missing). Preflight writes nothing, does not contact the running service and should not run concurrently with `next build` on the small server (about 200 MB).

### 4.3 Smoke test

`deployment/smoke.py <base-url> --mode direct|public [--content]`, standard library only, GET requests only, no user text.

| Check | `direct` (backend, `127.0.0.1:8000`) | `public` (through Nginx) |
|---|---|---|
| Catalog `available`, 22 scenarios, 8 configurations, anchor manifest in provenance | required | required |
| Explorer, baseline, time-machine, anomaly `available` | required | required |
| Symptom Watch, outcomes, knowledge, covidpred content | required | required |
| `/api/history/session` | `200` and `status: disabled` | **`403`** (proxy layer). A `200 disabled` here is a **FAIL**: it would mean the Nginx layer is gone |
| `/api/.env` | `404` | `404` |
| `--content` | The Phase 0 Step 9 comparison of three scenario/configuration pairs against the committed results, traces and installed observations (15 assertions per run) | same |

Output labels the scope explicitly. A `public` run from the server prints `scope=server-originated (does not prove external access)`. External browser acceptance remains a separate, manual step that is currently **BLOCKED**.

### 4.4 Logging

One line per stage, for example:

```text
stage=install artifact=anomaly-benchmark/v1 status=installed files=4 run_id=3f9c… source=ref
stage=preflight check=P2 artifact=anomaly-benchmark/v1 status=fail state=CORRUPTED file=observations.json expected=a890aad33dee3f79 actual=… run_id=…
```

- `run_id` is a random 32-hex correlation ID per invocation.
- Paths are relative to the repository; hashes are 16-character prefixes.
- No environment values, no absolute server paths, no user text.

---

## 5. Proposed file and directory structure

```text
backend/
├── repositories/
│   └── research_artifact_registry.py   NEW  spec, anchor reading, state classification (pure)
├── deployment/                          NEW  operator tools; never imported by the app
│   ├── __init__.py
│   ├── install_artifacts.py             NEW  CLI: --source-ref REF | --source-dir DIR, --dry-run
│   ├── preflight.py                     NEW  CLI: --env-file PATH, --full
│   └── smoke.py                         NEW  CLI: BASE_URL --mode direct|public [--content]
└── tests/
    ├── test_research_artifact_registry.py   NEW
    ├── test_install_artifacts.py            NEW
    ├── test_deployment_preflight.py         NEW
    └── test_deployment_smoke.py             NEW
docs/deployment/
├── phase-1-artifact-preflight-design.md     this document
└── phase-1-operator-runbook.md              NEW (with the implementation)
```

Not touched: `backend/research/anomalies/`, `backend/research/data/`, `backend/data/`, `docs/surveillance/`, `research_lab_repository.py` (that is Phase 2), `.gitignore`, `requirements*.txt`, frontend, environment files.

Invocation on the server (from `$REPO/backend`, with the service virtual environment):

```bash
"$VENV/bin/python" -m deployment.install_artifacts --source-ref refs/tags/research-artifact/anomaly-benchmark/v1
"$VENV/bin/python" -m deployment.preflight --env-file .env --full
"$VENV/bin/python" -m deployment.smoke http://127.0.0.1:8000 --mode direct --content
"$VENV/bin/python" -m deployment.smoke http://<public-domain> --mode public --content
```

---

## 6. Implementation plan

Each step ends with tests passing locally; nothing reaches GitHub or the server until its gate.

| Step | Work | Verification |
|---|---|---|
| 1 | `research_artifact_registry.py`: spec dataclass, `expected_files(root, spec)`, `classify(directory, expected)` | Unit tests for every state and anchor error, using synthetic fixtures in `tmp_path` |
| 2 | `install_artifacts.py` with `--source-dir` and `--dry-run` | Install, idempotency, refusal, crash-injection and lock tests |
| 3 | `--source-ref` (git `ls-tree`/`cat-file`) | Tests build a throwaway Git repository with an orphan commit in `tmp_path` |
| 4 | `preflight.py` (P1-P9) | Each check's pass and fail path; a read-only test snapshots the tree before and after |
| 5 | `smoke.py` | Local stub HTTP servers for direct and public behaviour |
| 6 | Full suite and pinned-output checks | 725 existing tests plus the new ones; all four `--check` runs PASS; `git status` shows only the new files |
| 7 | Clean-clone rehearsal (scratch clone, port 8003) | Preflight FAIL on the missing benchmark (exit 1, clear message) → install from a local tag → preflight PASS → full suite passes in the clone → smoke `direct` PASS |
| 8 | `phase-1-operator-runbook.md` | Every command rehearsed in step 7 |

Interpreter note: the local API environment is Python 3.14.2; the server runs 3.12.3. The code will avoid features newer than 3.12, and the server rehearsal (gate G8) is the authoritative 3.12 check. Creating a local 3.12 environment with FastAPI would need your approval.

---

## 7. Failure-mode analysis

| # | Failure | Detection | Behaviour | Residual risk |
|---|---|---|---|---|
| F1 | Benchmark absent (clean clone) | Classifier `ABSENT` | Preflight FAIL; installer installs from a trusted source | None |
| F2 | Empty or partial directory | `INCOMPLETE` | Refuse; never fill in or replace | Operator review needed |
| F3 | Byte change, truncation | `CORRUPTED` | Refuse; per-file hash prefixes logged | None |
| F4 | Self-consistent altered benchmark (scenario 7) | Anchor mismatch on `manifest.json` | Preflight FAIL; installer refuses | Runtime still accepts it until **Phase 2** if altered after preflight |
| F5 | Extra file, symlink, subdirectory | `UNEXPECTED` | Refuse | None |
| F6 | Tag moved or replaced | Source bytes mismatch the anchor | Nothing written; exit 1 | None |
| F7 | Tag not fetched | `git ls-tree` fails | Exit 2 with the exact fetch command | None |
| F8 | Transfer corrupted (fallback) | Source verification | Nothing written | None |
| F9 | Crash or power loss mid-install | Staging never renamed | Target absent or complete; leftover staging flagged by P7 | A hidden leftover folder until removed |
| F10 | Two installers at once | `flock` | Second exits 1 | None |
| F11 | Target created between check and rename (including an empty directory) | Re-check under lock | Refuse; no silent replace | Another non-installer process could still race; out of scope |
| F12 | Anchor modified or untracked | P1 / installer step 1 | Exit 2 | Trust ultimately rests on the deployed Git revision and the GitHub account |
| F13 | Generator code changed after freeze | P3 (`freeze.load()`, source-set check) | Preflight FAIL ("incompatible") | None |
| F14 | Tracked Phase 5.x output altered | P1 and P4 | Preflight FAIL | None |
| F15 | Platform changes analysis output (`--check` mismatch) | P9 | Preflight FAIL | Phase 0 showed analysis reproduces on the server; generation does not |
| F16 | `HISTORY_ENABLED=true` in `.env` or the environment | P6 | Preflight FAIL; value not printed | Nginx 403 remains a second layer |
| F17 | Nginx History rule removed | Smoke `public` gets `200 disabled` | Smoke FAIL | Detected only when smoke runs |
| F18 | Installer run as root | Effective UID check | WARN; files 0644/0755 stay readable by the service | Ownership differs from `<deploy-user>` |
| F19 | Disk full | Write error | Staging removed; target untouched | None |
| F20 | Preflight run during `next build` | Not detected | Memory pressure | Runbook ordering |

---

## 8. Test strategy and acceptance criteria

### 8.1 Tests (local, synthetic fixtures; no network, no real data)

- **Registry:** each state in section 2.3; anchor untracked, unparsable, wrong count, wrong prefix; scenario 7 reconstructed with a recomputed self-consistent manifest must be `CORRUPTED`.
- **Installer:**
  - absent → installed, with modes 0644/0755 and verified;
  - second run → `already_verified`, mtimes unchanged;
  - bad source → nothing created, no staging left;
  - existing non-verified target, including an empty directory → untouched;
  - `os.rename` and a write failure injected → staging removed, target absent;
  - lock held → exit 1;
  - `--dry-run` → no writes;
  - `--source-ref`: wrong names, an extra entry, a symlink entry (mode 120000) and a missing ref are all refused.
- **Never-generate guard:** the installer module imports neither `research.anomalies.benchmark` nor `freeze.freeze`.
- **Preflight:**
  - each P-check on pass and fail fixtures;
  - `HISTORY_ENABLED` evaluated from the file and overridden by the environment;
  - a sentinel secret in `.env` never appears in output;
  - exit codes 0/1/2;
  - the tree is unchanged after a run.
- **Smoke:**
  - stub servers: direct `200 disabled` passes, and direct `403` fails;
  - public `403` passes, and public `200 disabled` fails;
  - a missing anomaly section fails;
  - the scope label is printed.
- **Regression:** the full existing suite (725 tests); all four research `--check` runs PASS; no file under the pinned folders changes.

### 8.2 Acceptance criteria for Phase 1

1. In a clean clone, preflight exits 1 and names the missing artifact and the remedy.
2. Installing from the trusted tag in that clone, then running preflight, exits 0; the full backend suite then passes in the clone.
3. Every audit fault scenario (2-9) makes preflight exit non-zero, including scenario 7.
4. A second installer run is a verified no-op.
5. Interrupted installs leave the target absent or complete, never partial.
6. No code path generates the benchmark on the target; no tool writes outside the target and its own staging directory.
7. Smoke `direct` and `public` encode the two History layers; a `public` `200 disabled` fails.
8. No file under `backend/research/anomalies/`, `backend/data/`, `docs/surveillance/` or the benchmark directory changes; `.gitignore` unchanged; all `--check` runs PASS.
9. On the server (gate G8): the installer reports `already_verified` for the existing production copy, preflight `--full` PASS, smoke 12/12 `direct` and 12/12 `public` (server-originated), and a `/tmp` clone rehearsal installs from the tag on Ubuntu and passes preflight.
10. Logs carry `run_id`, contain no secrets, absolute server paths or environment values.

External browser acceptance is **not** a Phase 1 criterion; it stays **BLOCKED** by the ICP filing restriction.

---

## 9. Rollback

| What | Rollback |
|---|---|
| New code (`deployment/`, registry, tests) | Additive files with no runtime import. Revert the merge commit through a reviewed PR, or deploy the previous revision; no restart needed for the tools themselves |
| A fresh artifact install (only in a clean deployment) | The Phase 0 rollback: list the directory, remove `v1` after review, restart only if the running service must stop serving the cached copy |
| The production v1 copy | Not touched by Phase 1: the installer reports `already_verified` |
| Artifact tag | Harmless if left; deleting a pushed tag is a separate approved action. Old revisions do not depend on it once v1 is installed |
| Preflight blocking a release | Intended behaviour. Fix the cause; there is no override flag |

---

## 10. Approval gates

| Gate | Decision or action | Changes |
|---|---|---|
| **G1** | Approve this design | Nothing |
| **G2** | Decisions in section 11 | Nothing |
| **G3** | Implement on a local branch with tests (steps 1-8); report results | Local files only |
| **G4** | Commit, push, PR, merge of the code and runbook (each as you prefer to approve) | GitHub |
| **G5** | Create the artifact tag locally from the verified workstation copy; verify it in a scratch clone | Local Git objects |
| **G6** | Push the tag to GitHub | Public tag with synthetic data |
| **G7** | Server: `git pull --ff-only` and `git fetch` of the tag; no restart required | Server checkout |
| **G8** | Server: read-only preflight, smoke in both modes, `/tmp` clone rehearsal; then remove `/tmp` | `/tmp` only |
| **G9** | Update the deployment documents with the server evidence | Docs |

No gate opens the next automatically. Phase 2 (runtime anchor check) and later phases remain separate.

---

## 11. Decisions (approved 2026-12-13)

All six were approved as recommended.

| # | Question | Decision |
|---|---|---|
| 1 | Distribution | Git tag (option 3) is the primary source; the verified operator transfer (`--source-dir`) is the fallback |
| 2 | Tag name | `research-artifact/anomaly-benchmark/v1` |
| 3 | `.env` permissions (P8) | WARN in Phase 1 |
| 4 | `--full` (`research.anomalies --check`) | Optional flag, recommended on every release |
| 5 | Module location | New `backend/deployment/` package; anchor logic in `backend/repositories/research_artifact_registry.py` |
| 6 | Python 3.12 | No local 3.12 environment is installed. Code avoids features newer than 3.12; the server rehearsal (G8) is the authoritative 3.12 check |

---

## 12. Implementation notes (G3, 2026-12-13)

The implementation follows sections 2-11. These refinements were made while writing it. None changes the trust model, the gates or the decisions; they are listed for review.

| # | Refinement | Reason |
|---|---|---|
| 1 | Two helper modules beyond section 5: `backend/deployment/_common.py` (exit codes, stage log, Git trust checks) and `backend/tests/deployment_support.py` (throwaway Git repositories) | Shared by the three tools and the four test files, avoiding duplication |
| 2 | The installer reads and verifies the source **before** creating the parent folder or taking the lock (section 4.1 listed the lock first) | A rejected or unavailable source now creates nothing at all |
| 3 | P1 blocks tracked changes in all four protected folders, but untracked files only in the three pinned research folders (`docs/surveillance`, `backend/data`, `backend/research/anomalies`) | Untracked files there break the Phase 5.x `--check`; elsewhere they are harmless, and new, not-yet-committed modules must not block |
| 4 | P5 also loads the surveillance repository | It is a feature-required, tracked dataset loaded through application code |
| 5 | `--env-file` defaults to `backend/.env` | The file uvicorn loads from the service's working directory |
| 6 | Every log value has the repository's absolute path rewritten to `$REPO` | Exception text (for example `FileNotFoundError`) would otherwise reveal server paths |
| 7 | Smoke `--content` adds three checks (15 in total); there is no SKIP status, and a run passes only when the count of passed checks equals the planned count | A skipped mandatory check can never be reported as a pass |
| 8 | When the benchmark is absent, P3 and P4 also fail (they load it), next to P2's remedy | Each check is isolated and reports its own cause |

Known limitations (unchanged by design, recorded for the next phases):
- The runtime still accepts a self-consistent altered benchmark between preflight runs; the rehearsal showed `research_lab_repository` loading one. **Phase 2** closes this.
- P6 sees the env file and the operator's shell environment, not systemd `Environment=` lines; the direct smoke test checks the running service.
- Local tests ran on Python 3.14.2 only. **Python 3.12 is unverified until G8.**
- External browser acceptance remains **BLOCKED** by the ICP filing restriction.
