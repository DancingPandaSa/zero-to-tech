# Post-Phase 6 security and operations roadmap

Date: 2026-12-12 (Asia/Taipei). **Proposal only; implementation requires explicit approval.** No History security code, settings, scheduled jobs, remote services or Nginx configuration were changed. History remains disabled on the user-reported Alibaba Cloud deployment.

## Current boundary and release decision

The user has completed an HTTP deployment rehearsal: Ubuntu 24.04 LTS, Python 3.12.3, Nginx static export on port 80 and a same-origin proxy to Uvicorn `127.0.0.1:8000`. Page navigation/build and an API response were reported successful. Local UUID regression tests now cover real localhost and non-localhost HTTP. These are not public-production acceptance.

Two gates are distinct:

1. **Public application gate, even with History disabled:** trusted HTTPS, verified end-to-end APIs, loopback/network isolation, approved proxy trust, analysis endpoint abuse/input/logging/privacy review, and basic operational acceptance. Real visitors can type sensitive symptoms even if nothing is saved. A plain HTTP synthetic rehearsal is not a production release.
2. **Public History gate:** all applicable application gates plus deletion/revocation-safe recovery, health-data storage/privacy review, validated permissions, persistent storage, tested purge/backup/off-site retention and restoration controls. A disabled feature does not mean these controls are implemented.

References: [History public-deployment blockers](../germ-detective/history-design.md#103-public-deployment-blockers), [local operations record](../germ-detective/history-operations.md), and [deployment comparison](cloud-deployment-guide.md). Existing approved retention rules and API contracts remain authoritative; proposed changes must be separately designed and reviewed.

## Priorities, evidence and proposed controls

**P0** blocks public use in its stated scope. **P1** is required before enabling durable public History / declaring an operational release. **P2** is subsequent hardening or scale work. None is an implementation authorization.

### 1. P0 History — prevent deleted data and revoked sessions from returning after database loss

**Current evidence and risk:** `backend/services/history_lifecycle.py:restore_backup()` replays tombstones obtained by `_live_tombstones()` from the live database. If that database is lost, the default refuses to restore. The explicit lost-database override cannot recover deletions/revocations after the backup. An older backup can restore deleted health rows and previously revoked session hashes; a copied cookie may regain access. Normal tombstone replay and time expiry do not close this gap. It is a public History blocker.

**Proposed solution:** keep restore fail-closed. Design an independently durable deletion/revocation journal with a monotonic verified recovery boundary, stored outside the database failure domain. A deletion/clear acknowledgement must not succeed until its recovery evidence is durable; define crash ordering, retries and idempotency so failures do not create a false success. Recovery replays record deletions and session revocations through the required boundary before data becomes accessible. Refuse recovery when journal availability, integrity or completeness cannot be established. An independent export with an unverified gap is insufficient. If independence cannot be guaranteed, refuse restoring backups that could resurrect acknowledged deletions; do not silently use the override. Secret rotation alone does not remove restored health rows.

**Acceptance:** tests take a backup, delete a record, clear/revoke a session, copy its old cookie, then simulate total live-DB loss. Every supported restore path either restores safely without those rows/sessions or refuses before exposure. Test journal loss, stale journal, partial write, crash/retry, duplicate replay, expired data and old backup generations. Verify acknowledgements and recovery boundaries; count-only audit logs reveal no tokens or text. Retain recovery evidence for at least the oldest restorable local/off-site/snapshot generation plus the agreed purge safety period, subject to approved privacy policy.

**Dependencies:** retention inventory for every copy, storage failure model, transaction/durability design, privacy review of journal identifiers and restoration tests. Start here before approving any public History recovery procedure. No journal or schema change is made in this task.

### 2. P0 History — encryption and privacy review of stored health-related information

**Risk:** optional `message_text` and structured `result_json` can reveal health information. Existing consent, token hashing, private file modes and short retention are not encryption. Database, WAL/SHM, temporary restore copies, snapshots, backups and logs need a complete data-flow review. HTTP can expose transient input even when History is off.

**Proposed solution:** document data minimization, fields, purpose, consent, access, retention, deletion and threat model. Evaluate provider-managed disk/snapshot encryption versus application-level authenticated encryption and encrypted backup archives; select layers against host theft, backup disclosure and administrator access rather than claiming one layer covers all threats. Keep keys outside the data/backup failure domain, restrict access and define rotation/recovery. Review structured data as well as optional raw text. Keep original-text consent separately unchecked. Confirm the UI's deletion and anonymity promises match actual operational limits. No algorithm/library or encryption migration is selected without approval.

**Acceptance:** signed-off field/copy inventory and privacy wording; demonstrate no plaintext in the copies claimed to be encrypted, tamper detection and access denial, secure key recovery/rotation, no secrets/body contents in logs, and recoverability of retained backups without resurrecting deletions. Explicitly record residual operator access and physical-erasure limitations.

**Dependencies:** task 1 recovery design, cloud storage/key capabilities, key custody, jurisdiction/data-retention decisions and threat model. See [OWASP storage guidance](https://cheatsheetseries.owasp.org/cheatsheets/Cryptographic_Storage_Cheat_Sheet.html) and [key lifecycle guidance](https://cheatsheetseries.owasp.org/cheatsheets/Key_Management_Cheat_Sheet.html).

### 3. P0 History — startup file and directory permission validation

**Evidence/risk:** `backend/repositories/history_db.py:open_database()` creates private directories/files and reapplies database mode `0600`, but does not validate an already-existing parent directory. The earlier startup-warning statement in the design was an intended requirement, not implemented evidence. Existing restore/backup paths also require review; a permissive directory can expose, replace or remove files even when the database itself is `0600`.

**Proposal:** validate effective owner/access policy for DB, existing parent chain, backup directory, restore staging files, and SQLite WAL/SHM sidecars. Define a supported Linux ownership/mode/ACL/symlink policy. Refuse unsafe History startup with a clear, nonsecret diagnostic while preserving analysis availability. Do not silently chmod an unrelated shared directory; report an operator remediation procedure. Check policy again for newly created operational copies, not only startup.

**Acceptance:** isolated tests for safe and unsafe existing folders, ownership, symlink/path escape, group/world access, ACL-relevant deployments, WAL/SHM creation, backup/restore paths and failure isolation. Confirm actual Ubuntu service identity, parent traversal and umask without exposing content. Record platform-specific unsupported checks explicitly.

**Dependencies:** deployment service account, approved paths, persistent mount layout, encryption design and local/target OS tests.

### 4. P0 public application — trusted reverse proxy configuration

**Risk:** forged forwarded addresses can bypass per-client rate limits or poison audit evidence. Ignoring all proxy metadata is safe against spoofing but can collapse all visitors into a shared limiter bucket behind loopback Nginx. Blindly trusting every source (`*`) is unsafe. In-memory limits are per process and reset on restart.

**Proposal:** verify actual Nginx→Uvicorn hop and any load balancer/CDN before choosing an allowlist. Keep backend loopback-only; permit forwarding only from the known proxy peer. For the current single local Nginx hop, a reviewed future command may use `--proxy-headers --forwarded-allow-ips=127.0.0.1`; this is illustrative, not applied here. Define which edge overwrites/sanitizes external forwarding headers and how a legitimate chain is parsed. Never infer safety merely because Nginx appends an address. Review log retention and request paths; do not log bodies, cookies or CSRF values.

**Acceptance:** external access to port 8000 is denied; approved requests through Nginx yield the correct trusted client identity; an untrusted direct peer cannot override it. No wildcard trust; effective runtime settings and proxy config documented. One application process until a separate shared-rate-limit design is approved.

**Dependencies:** network diagram, security group/firewall, Uvicorn version, service launch flags, task 5 tests. [Uvicorn settings](https://uvicorn.dev/settings/) defines its trust controls; [Nginx proxy documentation](https://nginx.org/en/docs/http/ngx_http_proxy_module.html) describes forwarded-header behavior.

### 5. P0 public application — forged X-Forwarded-For and protocol testing

**Risk:** a configuration can appear correct for normal traffic yet trust a client-supplied leftmost address or scheme.

**Proposal:** after separately approving an isolated staging environment, send requests with fake `X-Forwarded-For`, multiple comma-separated entries, duplicate headers, IPv6 forms, spoofed `X-Real-IP` and `X-Forwarded-Proto`. Compare effective request identity/scheme at the application and actual proxy peer. Exercise rate limits under changing fake headers. Run only synthetic low-volume tests, never a production load attack.

**Acceptance:** arbitrary header changes cannot create new limiter identities, rewrite trusted protocol evidence or bypass origin/cookie protections. Trusted multi-hop chains, if present, have explicit independent tests; local direct access remains restricted. Record request IDs and effective values in test-only instrumentation with no health content. Remove test instrumentation before release.

**Dependencies:** task 4 allowlist/edge policy, known staging topology and approved rate limits. This adversarial test has not been performed against the cloud server.

### 6. P0 public application and History — HTTPS and secure cookies

**Risk:** HTTP discloses/intercepts symptom input and responses; the UUID fallback does not protect transport. Insecure cookies can expose saved History. Localhost's trustworthy-context exception is not TLS.

**Proposal:** user-led DNS/certificate/renewal setup for the existing Nginx architecture, reviewed HTTP→HTTPS policy and exact HTTPS frontend build origin. Verify no mixed content. Public History, if later approved, uses `COOKIE_SECURE=true`, exact HTTPS `PUBLIC_ORIGIN`, stable private CSRF secret and existing HttpOnly/SameSite cookie/origin controls. Evaluate HSTS only after stable HTTPS and recovery/renewal behavior are accepted; do not prematurely force subdomains.

**Acceptance:** trusted browser/curl chain without insecure flags; hostname, expiry and renewal checks; all six routes and APIs over HTTPS; no mixed content; cookie attributes/path and cross-origin mutation rejection when History is deliberately enabled in approved staging. History disabled means no session cookie should be created. Reject forged protocol/origin assumptions using task 5.

**Dependencies:** domain/DNS ownership, cloud ports, certificate issuance/renewal, build configuration, proxy policy and browser verification. Current local trusted-certificate check is **pending** at the user's direction; no certificates installed or warnings bypassed.

### 7. P1 / blocker before public History — persistent database storage

**Risk:** a database under an ephemeral release directory can disappear during redeploy or rollback. A local backup on the same disk is not disaster recovery.

**Proposal:** dedicate private persistent paths outside frontend/static roots and replaceable releases; identify owner, mount, capacity, encryption and backup boundaries. Persist the DB and required sidecars coherently, not just a copied live `.db`. Keep a single Uvicorn instance for the current SQLite/in-memory limiter design; do not introduce distributed storage in this task.

**Acceptance:** save synthetic records in approved staging, restart process, reboot host, republish frontend/backend and verify retention/session continuity. Check disk-full/read-only/missing-mount failures fail safely; accidental blank storage must not silently establish a successful recovery. All private-file URL probes fail. Verify runtime path and release rollback behavior.

**Dependencies:** tasks 1–3, storage encryption/permissions, startup mount/service ordering and operator recovery practice.

### 8. P1 / blocker before public History — scheduled backups and daily purges

**Risk:** the in-process cleanup stops when the app stops; expired backups can persist without an external scheduler. A documented command is not proof that it runs or alerts on failure.

**Proposal:** review existing `scripts.backup_history_db` and `scripts.purge_history` plus `history_lifecycle` instead of duplicating them. Schedule consistent SQLite backups at an agreed interval and purge at least daily (default app interval is 60 minutes while running). Define UTC schedule, exclusivity/overlap behavior, least-privilege identity, count-only logs and failure monitoring. Apply the approved seven-day maximum backup retention and retention semantics to every copy; do not add cron/systemd timers now.

**Acceptance:** demonstrate scheduler runs while the app is stopped, expired live data/backups are removed, missed/failing runs alert, concurrent jobs do not corrupt copies, and the oldest retained copy matches policy. Verify deletion timing promises against actual intervals; the configured default eight-day backup deletion bound is conditional on successful scheduled cleanup and no longer-lived copies, not guaranteed physical erasure.

**Dependencies:** persistent storage, owner identity, task 1 deletion journal retention, backup encryption and operator notification process. Schedule approval must name the actual commands and storage locations.

### 9. P1 / blocker before public History — encrypted off-site backups

**Risk:** same-host backups fail with host loss; plain off-site copies increase disclosure and deleted-data retention risks. Independent object versions or snapshots may outlive the app's retention policy.

**Proposal:** choose an approved encrypted off-site destination and key recovery process, encrypt before transfer where required by the threat model, verify integrity, restrict access and inventory object versions/replicas/snapshots. Keep keys independent of data backups. Apply retention/deletion policy to every version and copy; reconcile recoverability with deletion-journal durability. Do not upload anything during planning.

**Acceptance:** recover a retained encrypted synthetic backup on an isolated host; demonstrate wrong-key/access rejection and tamper detection; expiry verified across versions/replicas; recovered rows/sessions respect task 1. Record successful transfer, age and restore readiness without logging secrets.

**Dependencies:** tasks 1, 2, 7 and 8, destination approval, key custody, provider lifecycle guarantees and costs.

### 10. P1 / blocker before public History — restoration and disaster recovery

**Risk:** an untested backup may be inconsistent, unusable without its key, or restore deleted content. A rollback can reintroduce old application/schema assumptions.

**Proposal:** define recovery point/time objectives for approval, perform backup integrity checks and a non-destructive drill in isolated private storage. Restore dry-run first; require stopped writers and reviewed apply procedure. Reconcile schema/release compatibility, tombstones/revocations, keys, expiry, permissions and counts before traffic. The current lost-live-DB override is not an acceptable public release recovery plan. Do not destroy the working DB to simulate a disaster; use a separate test copy.

**Acceptance:** restore with surviving DB and with simulated total DB loss; prove no acknowledged deletion/revocation returns, expired data is unavailable, integrity check succeeds and counts/provenance reconcile. Missing keys/journal/corrupt copies refuse safely. Measure actual RPO/RTO against approved objectives. Demonstrate operator-led rollback without data leakage and keep evidence of the drill.

**Dependencies:** all History data-lifecycle tasks, approved RPO/RTO, backup generations, recovery credentials and manual review.

### 11. P0 public application / P1 History — cloud deployment acceptance

**Risk:** build success, local browser tests and one proxied API 200 do not prove real end-to-end production behavior. `nohup` does not prove reboot persistence. An open analysis endpoint needs its own protections even when History is off.

**Proposal:** user executes a staged checklist with release IDs, target Python/Node/package compatibility, full page/API browser checks, trusted HTTPS, network isolation, reviewed forwarded identity, supervised process lifecycle and sanitized logging. Review analysis request validation, body/rate limits, error behavior and privacy wording as a separate approved security implementation. Use the existing Nginx layout. Then, only after History-specific gates pass, seek separate permission to enable History in staging before any public enablement.

**Acceptance:** all routes work on direct entry and navigation, API/charts agree, all research tabs load, valid tracing/errors, no UUID runtime failure, no unexpected console errors, no real text in logs, no private static files, backend survives approved process/reboot tests and target regression/build results are recorded. With History disabled, confirm blocked/disabled behavior and no DB creation. With History later enabled in approved staging, add cookie/CSRF/consent, persistence, deletion, backup and recovery drills. Maintain rollback and monitoring evidence. Do not equate a vulnerability/dependency review with a guarantee of security.

**Dependencies:** tasks 4–6 and analysis-endpoint review for public site; all applicable tasks 1–10 for History. Updated cloud browser, HTTPS and production security acceptance remain pending.

## Suggested learner-led sequence

1. Review and manually deploy the narrow UUID fix; practise DevTools tracing with synthetic inputs. Record actual cloud results.
2. Approve and practise trusted HTTPS, exact build origin, process supervision and proxy/spoofing verification; keep History off.
3. Review privacy/threat model and deletion-safe recovery design before approving any History storage changes.
4. Implement separately approved permission, persistence, encryption/key and scheduling controls with targeted adversarial tests.
5. Practise encrypted off-site backup and isolated loss/recovery with copied synthetic databases; demonstrate deletion conservation.
6. Review acceptance evidence. Enable History only under a separate explicit decision; never as a side effect of deployment.

At each step, keep production services, operational scripts and UI responsibilities separate. Reuse existing lifecycle/repository interfaces; add only abstractions that isolate a genuine storage/key dependency. Do not move analytical business rules into proxy configuration or frontend rendering. No redesign, research regeneration or practice-file changes are required for this roadmap.

## Required evidence before release approval

Maintain a checklist with owner, approved scope, release ID, exact command, observed result and unresolved limitation. Add tests for each security failure mode, rather than relying on the general 725-test result. Record storage/key/retention design, trusted-hop diagram, spoofing evidence, target browser/TLS results, scheduler runs, backup integrity and measured disaster-recovery outcomes. Protect the evidence itself: no tokens, health text, real server addresses or private configuration in public documentation.

Public access controls, formal legal/privacy obligations, independent penetration testing and clinical validation are not established by this portfolio exercise. Any scope expansion or new dependency needs a separate proposal. No individual infection predictions or real-world epidemiological claims are introduced.
