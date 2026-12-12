# Germ Detective history: operations runbook

How to run the saved analysis history with the pages, the API and the database together, and how to back it up,
restore it and check it. Design and reasons: [`history-design.md`](history-design.md) (sections 7.5–7.8 and 8).

**Status: History Phases 1–6 completed locally; Phase 6 approved (2026-12-12). Not production-ready.**
The Apache exercise in sections 9–10 is a local History rehearsal. Separately, the user reports an Alibaba Cloud
Ubuntu/Nginx HTTP deployment with History disabled, successful static navigation/build and an API response.
HTTPS, process persistence, complete cloud browser integration and production security acceptance remain unverified.
Do not replace Nginx with Apache or enable History as part of the UUID fix. See the
[cloud comparison/manual guide](../deployment/cloud-deployment-guide.md) and
[planning-only security roadmap](../deployment/post-phase-6-security-roadmap.md). Resolve section 10.3 of the design
before public History use, including deletion/revocation-safe database-loss recovery and health-text privacy.
The production settings and mutation/restore exercises below are conditional future instructions, not current cloud settings.

---

## 1. What runs

```
browser ──► reverse proxy (one origin, HTTPS in production)
              ├─ /api/*  ──► uvicorn main:app on 127.0.0.1:8000 (one instance)
              │                 └─► GERM_LAB_DB_PATH      (file 0600)   ┐ persistent volume
              │                     GERM_LAB_BACKUP_DIR   (folder 0700) ┘ (private, never served)
              └─ /*      ──► frontend/out/  (static files from `npm run build`)
```

* **One origin.** Pages and API share scheme, host and port, so the cookie is first-party and the browser sends no
  CORS preflight. `CORS_ORIGINS` is empty.
* **One uvicorn instance.** SQLite lives in one file on one machine; rate limits are counted in memory per process.
* **A persistent volume** holds the database and the backups. A container's own disk is erased on redeploy: without a
  volume, keep `HISTORY_ENABLED=false`.

## 2. What any reverse proxy must do

Your course's proxy (Caddy, nginx, a platform's router, …) can replace the Apache example in section 9 if it does all
of this:

| # | Requirement | How to check |
|---|---|---|
| P1 | Terminate HTTPS for the public origin | `curl -I https://<origin>/` |
| P2 | `/api/*` → `http://127.0.0.1:8000/api/*`, path unchanged | `curl https://<origin>/api/history/session` returns JSON |
| P3 | Everything else → `frontend/out/`; `/detective` serves `detective.html`; unknown paths → `404.html` | `curl -I https://<origin>/detective` is `200 text/html` |
| P4 | Add `X-Forwarded-For` (append the client address) and `X-Forwarded-Proto: https` | uvicorn's access log shows the visitor's address with port `0` (section 6.3) |
| P5 | Pass `Set-Cookie`, `Origin` and `X-CSRF-Token` through unchanged | a save works and the cookie has `Path=/api/history` |
| P6 | Never serve the database folder, `.env` or the backend source | `curl -I https://<origin>/germ_lab.db` is `404` |
| P7 | Access logs: address, time, method, path, status. Never cookies, headers or bodies | read the log format |

uvicorn listens on `127.0.0.1` only, so nothing can reach it except through the proxy.

## 3. Variables (production, same origin)

Full list with defaults: `backend/.env.example`. Set these; keep the rest at their defaults.

| Variable | Value | Why |
|---|---|---|
| `HISTORY_ENABLED` | `true` | only with a persistent volume |
| `GERM_LAB_DB_PATH` | `/data/germ_lab.db` | on the volume; must end in `.db`, `.sqlite` or `.sqlite3` |
| `GERM_LAB_BACKUP_DIR` | `/data/backups` | on the volume |
| `GERM_LAB_SECRET_KEY` | 32+ random characters, from the host's secret store | missing → history `unavailable` in production mode |
| `PUBLIC_ORIGIN` | `https://<origin>` | the only origin allowed to change data |
| `CORS_ORIGINS` | empty | same origin: no cross-origin callers |
| `COOKIE_SECURE` | `true` | requires an `https` `PUBLIC_ORIGIN`, otherwise start-up refuses |
| `FORWARDED_ALLOW_IPS` | the proxy's address only (e.g. `127.0.0.1`) | never `*`; empty would make every visitor look like the proxy |
| `GERM_LAB_RELEASE` | the git commit, e.g. `619b58c` | stored with each record |

Generate a secret without printing it anywhere shared:
`python -c "import secrets; print(secrets.token_urlsafe(32))"`. Keep any `.env` file that holds it at mode `0600`
(`chmod 600 .env`).

## 4. First start

Run from the repository root unless stated.

1. **Volume:** `mkdir -p /data && chmod 700 /data` (the app creates the file `0600` and the backup folder `0700`).
2. **Frontend build** with the public origin (it is inlined at build time):
   `cd frontend && NEXT_PUBLIC_API_URL=https://<origin> npm run build` → `frontend/out/`.
3. **Backend:** `cd backend && uvicorn main:app --env-file <env file> --host 127.0.0.1 --port 8000`.
   Expected log lines: `stage=migrate status=ok version=2` (first start only), `stage=history_init status=enabled`.
4. **Proxy:** start it with the rules of section 2.
5. **Check:** `curl -s https://<origin>/api/history/session` → `"status":"enabled"` and `"deletion_days":8`.

## 5. Routine operation

| Task | Command (from `backend/`, with the app's variables loaded) | Schedule |
|---|---|---|
| Backup | `python -m scripts.backup_history_db` | daily |
| External purge | `python -m scripts.purge_history` | hourly, if the platform may sleep the app |
| Integrity | `sqlite3 <backup> "PRAGMA integrity_check;"` → `ok` | after each backup (the script already checks) |
| File modes | `stat -f "%Sp %N" /data /data/germ_lab.db /data/backups` (Linux: `stat -c "%A %n"`) → `drwx------`, `-rw-------` | weekly |

Load variables from an env file into the shell: `set -a; . <env file>; set +a`.

Example crontab lines (**not installed in the rehearsal**; adapt paths, and use the platform's scheduler if it has
one):

```cron
15 3 * * *  cd /srv/germ-lab/backend && set -a && . /srv/germ-lab/history.env && set +a && /srv/germ-lab/.venv/bin/python -m scripts.backup_history_db
5  * * * *  cd /srv/germ-lab/backend && set -a && . /srv/germ-lab/history.env && set +a && /srv/germ-lab/.venv/bin/python -m scripts.purge_history
```

The app already purges at start-up and every `PURGE_INTERVAL_MINUTES`. The privacy text promises removal within
`deletion_days` (default 8): **that promise holds only while a purge runs at least daily**, either inside the app or
from the scheduler.

**Logs** contain stages, statuses, counts and request ids only: never symptom text, tokens, cookies or CSRF tokens.
The proxy's access log does contain visitor addresses and paths (including record ids): treat it as personal data and
rotate it.

## 6. Checks that prove the setup

### 6.1 Persistence

Save an analysis, restart uvicorn, reload the page: the record is still listed. While uvicorn is stopped, the pages
still load and history calls get the proxy's `503` ("Request failed with status 503." in the page).

### 6.2 What "persistent" means

Stop the app and delete the volume folder, then start again: the app creates an empty database; the old cookie finds
nothing and the server tells the browser to drop it. **The volume is the data.** Losing it loses every history, and
its deletion tombstones (see 7.3).

### 6.3 Client address and rate limits

With `FORWARDED_ALLOW_IPS=<proxy address>`, uvicorn's access log shows `<visitor address>:0` (port `0` = taken from
`X-Forwarded-For`). With it empty, every request shows the proxy's address: all visitors share **one** rate-limit
bucket (10 new sessions per hour for the whole site). On a real host also check that a request sending its own
`X-Forwarded-For: 203.0.113.9` is still logged with the visitor's real address.

## 7. Backup and restore

### 7.1 Backup

`python -m scripts.backup_history_db` is safe while the app runs (SQLite online backup). Output:

```
backup created: germ_lab-YYYYMMDDTHHMMSSZ.db
old backups removed: N
```

Backups older than `BACKUP_RETENTION_DAYS` (default 7) are removed by every backup and every purge. Copies taken off
the host must be encrypted first (`history-design.md` section 7.8).

### 7.2 Restore drill

1. Back up the live database first if it is still readable (step 7.1).
2. **Dry run** (the app may keep running): `python -m scripts.restore_history_db <backup>`. Read the counts:
   `deletions replayed`, `expired by time and purged`, `restored database holds`. The live file is not changed.
3. **Stop the app.**
4. `python -m scripts.restore_history_db <backup> --apply` → `live database replaced`.
5. `sqlite3 /data/germ_lab.db "PRAGMA integrity_check;"` → `ok`; file mode `-rw-------`.
6. Start the app and check `GET /api/history/session`.

Deletions and cleared histories made after the backup stay deleted: the restore copies the live database's
tombstones into the backup before it is used. A cookie copied before a "Delete all" does not work after the restore.

### 7.3 When the live database is lost

The restore refuses, because the deletions made after the backup cannot be replayed. Passing `--live-db-lost` restores
anyway and prints a warning: **records and sessions deleted after the backup come back** until they expire. Use it
only when that is accepted; this gap is a public-deployment blocker (`history-design.md` 7.7 and 10.3).

## 8. Troubleshooting

| Symptom | Likely cause | Check |
|---|---|---|
| `"status":"disabled"` | `HISTORY_ENABLED` not `true` in the app's environment | `--env-file` path; shell variables win over the file |
| `"status":"unavailable"` | invalid setting, missing secret in production, or the volume cannot be written | start-up log: `stage=history_init status=failed error=…` names the stage and variable |
| Start-up stops with `ConfigError` | an invalid `CORS_ORIGINS` or `PUBLIC_ORIGIN` entry | the message names the variable and rule |
| `403 ORIGIN_NOT_ALLOWED` | the page's origin is not `PUBLIC_ORIGIN` (wrong scheme, port or host) | compare the browser address bar with `PUBLIC_ORIGIN` exactly |
| Save works but the list is empty after reload | cookie not stored: `COOKIE_SECURE=true` over plain HTTP, or a proxy dropping `Set-Cookie` | browser dev tools → cookies for `/api/history` |
| `429 RATE_LIMITED` for everyone | `FORWARDED_ALLOW_IPS` empty behind the proxy | section 6.3 |
| `503` HTML page from the proxy | uvicorn is not running or not on the proxied port | `curl http://127.0.0.1:8000/api/history/session` on the host |

## 9. Reference: the rehearsal proxy (Apache on macOS)

macOS includes Apache (`/usr/sbin/httpd`); the rehearsal ran it as the normal user with its own config file, without
changing the system configuration. Paths below are placeholders.

```apache
ServerRoot "/usr"
Listen 127.0.0.1:3003
ServerName localhost
LoadModule mpm_event_module libexec/apache2/mod_mpm_event.so
LoadModule unixd_module libexec/apache2/mod_unixd.so
LoadModule authz_core_module libexec/apache2/mod_authz_core.so
LoadModule dir_module libexec/apache2/mod_dir.so
LoadModule mime_module libexec/apache2/mod_mime.so
LoadModule log_config_module libexec/apache2/mod_log_config.so
LoadModule headers_module libexec/apache2/mod_headers.so
LoadModule rewrite_module libexec/apache2/mod_rewrite.so
LoadModule proxy_module libexec/apache2/mod_proxy.so
LoadModule proxy_http_module libexec/apache2/mod_proxy_http.so

DefaultRuntimeDir "<work>/run"
Mutex file:<work>/run default
PidFile "<work>/run/httpd.pid"
ErrorLog "<work>/httpd-error.log"
LogFormat "%h %t \"%m %U\" %>s %b" brief
CustomLog "<work>/httpd-access.log" brief
TypesConfig /private/etc/apache2/mime.types

DocumentRoot "<repo>/frontend/out"
<Directory "/">
    Require all denied
</Directory>
<Directory "<repo>/frontend/out">
    Require all granted
    Options -Indexes
    AllowOverride None
</Directory>
DirectoryIndex index.html
ErrorDocument 404 /404.html

ProxyRequests Off
ProxyPreserveHost On
ProxyPass        /api/ http://127.0.0.1:8003/api/
ProxyPassReverse /api/ http://127.0.0.1:8003/api/
<Location "/api/">
    Require all granted
</Location>

RewriteEngine On
RewriteCond %{REQUEST_URI} !^/api/
RewriteCond %{DOCUMENT_ROOT}%{REQUEST_URI}.html -f
RewriteRule ^/(.+?)/?$ /$1.html [L]
```

For HTTPS add (macOS's Apache accepts `+TLSv1.2` here, not `+TLSv1.3`):

```apache
LoadModule ssl_module libexec/apache2/mod_ssl.so
SSLEngine on
SSLCertificateFile "<work>/tls/localhost.crt"
SSLCertificateKeyFile "<work>/tls/localhost.key"
SSLProtocol -all +TLSv1.2
RequestHeader set X-Forwarded-Proto "https"
Header always set Strict-Transport-Security "max-age=300"
```

Commands: `httpd -f <conf> -t` (check), `-k start`, `-k stop`. A local self-signed certificate:
`openssl req -x509 -newkey rsa:2048 -nodes -days 2 -subj "/CN=localhost" -addext "subjectAltName=DNS:localhost"
-keyout localhost.key -out localhost.crt` (keep the key `0600`; `.gitignore` already excludes `*.key` and `*.pem`).

## 10. Rehearsal record (Phase 6, 2026-12-12)

Local machine, synthetic data only, everything in a temporary folder: proxy on `127.0.0.1:3003` (HTTP) and `:3004`
(HTTPS), uvicorn on `127.0.0.1:8003`, release `619b58c`, a rehearsal env file (not `backend/.env`).

| Step | What was done | Result |
|---|---|---|
| 4.2 | `NEXT_PUBLIC_API_URL=http://localhost:3003 next build` | built; the origin is inlined, no `localhost:8000` left |
| 4.3 | uvicorn with the env file | `migrate version=1,2`, `history_init status=enabled`; volume `drwx------`, file `-rw-------` |
| 2 P2/P3 | `/`, `/detective`, `/map`, `/api/infections`, `/nope` through the proxy | 200, 200, 200, 200 JSON, 404 |
| 4.5 | `GET /api/history/session` through the proxy | `enabled`, `deletion_days` 8 |
| 6.1 | two saves, restart uvicorn, list | both records listed after the restart; while stopped the pages loaded and the API answered `503` |
| 6.1 | real browser (headless) on `/detective`: save, reload, list | 7/7 checks; cookie `HttpOnly`, `SameSite=Lax`, `Path=/api/history`; **0** CORS preflights in the proxy log |
| 6.3 | proxy with `FORWARDED_ALLOW_IPS=127.0.0.1`, then empty | `127.0.0.1:0` (from the header); then `127.0.0.1:58932` (the proxy itself) |
| 7.1 | backup while running | `germ_lab-20261212T084621Z.db`, `-rw-------`, integrity `ok` |
| 7.2 | "Delete all" after the backup, cookie copied first; stop; dry run; `--apply` | `deletions replayed: tombstones_copied=1 records=2 sessions=1`; restored file `-rw-------`, integrity `ok`; the copied cookie found nothing |
| 6.2 | save; stop; delete the volume folder; start; same cookie | empty database created; `0` records; the server removed the cookie |
| 3 | `COOKIE_SECURE=true` with an `http` origin | refused: `PUBLIC_ORIGIN must use https when COOKIE_SECURE=true.` |
| 3 | HTTPS proxy (self-signed), `COOKIE_SECURE=true`, `PUBLIC_ORIGIN=https://localhost:3004` | save `201`, list 1; cookie `Secure`; `Strict-Transport-Security` sent |
| 5 | logs scanned | no tracebacks; no symptom text, cookies or CSRF tokens in uvicorn or proxy logs |

Not rehearsed: a real host, a real certificate, a scheduler (crontab not installed), encrypted off-host backups, and
the forged `X-Forwarded-For` check of 6.3 (locally the visitor and the proxy share `127.0.0.1`, which is trusted).
