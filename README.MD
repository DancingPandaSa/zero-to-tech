# Germ Lab

A full-stack healthcare data analytics and educational research platform for exploring COVID-19, influenza, symptom patterns, and synthetic disease surveillance data.

Germ Lab is an independent portfolio project designed to demonstrate healthcare analytics, data engineering, API development, frontend visualization, database management, and cloud deployment.

> **Disclaimer:** This project is intended for educational and research purposes only. It is not a clinical diagnostic tool, a validated prediction system, or a substitute for professional medical advice.

---

## 1. Project Overview

### Project Objectives

The main objectives of Germ Lab are to:

- Explore COVID-19 and influenza data through interactive visualizations.
- Transform healthcare data into meaningful analytical insights.
- Extract symptom information from natural language.
- Explore relationships between documented symptoms and laboratory-positive specimens.
- Investigate synthetic disease surveillance patterns through reproducible research workflows.
- Build and deploy a complete full-stack application in a Linux cloud environment.
- Apply software engineering practices to healthcare data analytics.

### Main Features

| Module | Description |
|---|---|
| Home | Introduction to the platform and its analytical modules. |
| Virus Tracker | Interactive COVID-19 and influenza trend visualizations. |
| Germ Detective | English natural language symptom extraction and educational health information. |
| Infection Map | Geographic visualization of infection data. |
| Symptom Watch | Analysis of synthetic symptom and laboratory surveillance data. |
| Research Lab | Educational research, statistical analysis, baseline comparisons, and anomaly exploration. |
| Analysis History | Consent-based analysis history infrastructure using SQLite. Currently disabled for deployment testing. |

### Application Routes

| Route | Page |
|---|---|
| `/` | Home |
| `/dashboard` | Virus Tracker |
| `/detective` | Germ Detective |
| `/map` | Infection Map |
| `/surveillance` | Symptom Watch |
| `/research` | Research Lab |

---

## 2. Technology Stack

### Frontend

| Technology | Purpose |
|---|---|
| JavaScript | Frontend application development |
| React | Component-based user interfaces |
| Next.js | Application routing and static site generation |
| HTML5 | Page structure |
| CSS3 | Responsive layouts and visual styling |
| Node.js | JavaScript development and build environment |
| npm | JavaScript dependency management |
| Turbopack | Frontend compilation and optimization |

### Backend

| Technology | Purpose |
|---|---|
| Python | Backend development and data processing |
| FastAPI | REST API development |
| Uvicorn | ASGI application server |
| Pydantic | Request validation and data schemas |
| python-dotenv | Environment variable management |
| SQLite | Session and analysis history storage |
| JSON | Structured data and medical knowledge storage |

### Data Analytics and Research

| Technology | Purpose |
|---|---|
| NumPy | Numerical computing |
| SciPy | Scientific and statistical analysis |
| scikit-learn | Machine learning experiments and evaluation |
| LightGBM | Experimental machine learning research |
| Python-based NLP | Rule-based symptom extraction |

Machine learning research components are experimental and are not presented as clinically validated models.

### Testing and Quality Assurance

- Pytest for backend testing.
- Frontend automated tests.
- API contract testing.
- Data quality validation.
- Regression testing.
- Production build verification.
- Browser-based functional testing.

### Deployment and Infrastructure

| Technology | Purpose |
|---|---|
| Git | Version control |
| GitHub | Source code management |
| Linux | Server operating environment |
| Ubuntu 24.04 LTS | Cloud server operating system |
| Alibaba Cloud | Cloud hosting |
| SSH | Remote server administration |
| Nginx | Static web hosting and reverse proxy |
| nohup | Background process execution |
| HTTP / HTTPS | Web communication |

---

## 3. System Architecture

Germ Lab follows a separated frontend and backend architecture.

The frontend is built using Next.js static export, while the backend provides REST APIs through FastAPI.

Nginx serves the static frontend files and forwards API requests to the backend.

```mermaid
flowchart TD
    A[User Browser] --> B[Nginx - Port 80 or 443]

    B -->|Page requests| C[Next.js Static Frontend]
    B -->|API requests| D[FastAPI - Port 8000]

    C --> E[HTML CSS JavaScript]

    D --> F[Symptom Extraction Service]
    D --> G[Surveillance Analytics]
    D --> H[Research Services]
    D --> I[History Service]

    F --> J[Medical Knowledge JSON]
    G --> K[Surveillance Datasets]
    H --> L[Research Artifacts]
    I --> M[SQLite Database]
```

### Deployment Architecture

```text
Local Development
    |
    | git commit / git push
    v
GitHub Repository
    |
    | git pull
    v
Alibaba Cloud Ubuntu Server
    |
    +-- Nginx
    |   |
    |   +-- Port 80: HTTP
    |   +-- Port 443: HTTPS (planned)
    |
    +-- Frontend
    |   |
    |   +-- Next.js Static Export
    |   +-- frontend/out/
    |
    +-- Backend
    |   |
    |   +-- FastAPI
    |   +-- Uvicorn
    |   +-- 127.0.0.1:8000
    |
    +-- Data Layer
        |
        +-- JSON Datasets
        +-- Medical Knowledge
        +-- Research Artifacts
        +-- SQLite History Database
```

The backend is bound to the server's loopback interface. External users access the application through Nginx rather than connecting directly to FastAPI.

---

## 4. Project Structure

```text
zero-to-tech/
|
|-- README.MD
|
|-- frontend/
|   |-- app/
|   |-- components/
|   |-- css/
|   |-- data/
|   |-- lib/
|   |   +-- api.js
|   |-- scripts/
|   |-- tests/
|   |-- .env.example
|   |-- .env.local
|   |-- .env.production
|   |-- next.config.mjs
|   |-- package.json
|   |-- package-lock.json
|   +-- out/
|
|-- backend/
|   |-- data/
|   |-- models/
|   |-- repositories/
|   |-- research/
|   |-- routers/
|   |-- schemas/
|   |-- scripts/
|   |-- services/
|   |-- tests/
|   |-- config.py
|   |-- dependencies.py
|   |-- errors.py
|   |-- middleware.py
|   |-- main.py
|   |-- practice2.py
|   |-- practice3.py
|   |-- practice4.py
|   |-- practice_storage.py
|   |-- requirements.txt
|   |-- requirements-dev.txt
|   |-- requirements-research.txt
|   |-- .env.example
|   +-- .env
|
+-- docs/
```

Environment files, virtual environments, installed dependencies, generated build artifacts, and local databases are generally excluded from version control.

The `practice*.py` files are separate learning exercises and are not the production backend entry point.

---

## 5. Local Development

### Prerequisites

Install the following tools before running the application:

- Git
- Python
- Node.js
- npm

Python 3.12.3 has been successfully used in the Linux deployment environment.

Always check the repository's dependency requirements before selecting other Python or Node.js versions.

### Step 1: Clone the Repository

```bash
git clone https://github.com/DancingPandaSa/zero-to-tech.git

cd zero-to-tech
```

### Step 2: Set Up the Python Backend

Create a Python virtual environment from the project root:

```bash
python3 -m venv .venv
```

Activate the virtual environment on macOS or Linux:

```bash
source .venv/bin/activate
```

Enter the backend directory:

```bash
cd backend
```

Install the required Python dependencies:

```bash
python -m pip install -r requirements.txt
```

Verify the installed dependencies:

```bash
python -m pip check
```

### Step 3: Configure Backend Environment Variables

Create the local environment file:

```bash
cp -n .env.example .env
```

Open the environment file and configure the required values.

Example local configuration:

```dotenv
CORS_ORIGINS=http://localhost:3000,http://localhost:3005

PUBLIC_ORIGIN=http://localhost:3000

HISTORY_ENABLED=false
```

Keep the remaining configuration values consistent with the provided environment template.

### Step 4: Start the Backend

From the `backend/` directory:

```bash
python -m uvicorn main:app \
  --env-file .env \
  --no-proxy-headers \
  --host 127.0.0.1 \
  --port 8000 \
  --reload
```

The backend API will be available at:

```text
http://localhost:8000
```

Interactive Swagger API documentation:

```text
http://localhost:8000/docs
```

Test the backend:

```bash
curl http://localhost:8000/api/infections
```

### Step 5: Set Up the Frontend

Open another terminal and enter the frontend directory:

```bash
cd zero-to-tech/frontend
```

Install frontend dependencies:

```bash
npm ci
```

Create the local frontend environment file:

```bash
cp -n .env.example .env.local
```

Configure `.env.local`:

```dotenv
NEXT_PUBLIC_API_URL=http://localhost:8000
```

Start the Next.js development server:

```bash
npm run dev
```

Open the application in a browser:

```text
http://localhost:3000
```

### Local Development Architecture

```mermaid
flowchart LR
    A[Browser] --> B[Next.js localhost:3000]
    B -->|HTTP API| C[FastAPI localhost:8000]
    C --> D[Data and Services]
```

The frontend and backend run on different ports during local development.

CORS configuration allows the frontend to communicate with the backend.

---

## 6. Server Deployment

### Deployment Environment

The application has been deployed for testing on an Alibaba Cloud Ubuntu server.

| Component | Deployment Environment |
|---|---|
| Cloud Provider | Alibaba Cloud |
| Operating System | Ubuntu 24.04 LTS |
| Python | 3.12.3 |
| Web Server | Nginx |
| Backend Server | Uvicorn |
| Frontend Deployment | Next.js Static Export |
| Database | SQLite infrastructure |
| Public HTTP Port | 80 |
| Internal Backend Port | 8000 |

### Step 1: Connect to the Remote Server

```bash
ssh YOUR_USERNAME@YOUR_SERVER_IP
```

### Step 2: Clone or Update the Repository

For a new deployment:

```bash
git clone https://github.com/DancingPandaSa/zero-to-tech.git

cd zero-to-tech
```

For an existing deployment, first check the current Git status:

```bash
cd ~/zero-to-tech

git status

git branch -vv
```

Switch to the main branch:

```bash
git switch main
```

Fetch remote updates and remove stale remote-tracking branches:

```bash
git fetch --prune
```

Download the latest version:

```bash
git pull --ff-only origin main
```

Verify the synchronization:

```bash
git status

git log -1 --oneline
```

Do not overwrite uncommitted changes or force-reset the deployment directory without reviewing its current state.

### Step 3: Install Python Virtual Environment Support

Check the installed Python version:

```bash
python3 --version
```

On Ubuntu with Python 3.12, install virtual environment support if it is missing:

```bash
sudo apt update

sudo apt install python3.12-venv -y
```

### Step 4: Create the Backend Virtual Environment

```bash
cd ~/zero-to-tech/backend

python3 -m venv --prompt=covid_flu .venv
```

Activate the environment:

```bash
source .venv/bin/activate
```

Install the backend dependencies:

```bash
python -m pip install -r requirements.txt
```

If package downloads time out, increase the timeout and retry settings:

```bash
python -m pip install -r requirements.txt \
  --timeout 120 \
  --retries 10
```

Verify dependency consistency:

```bash
python -m pip check
```

### Step 5: Configure the Backend

Create the deployment environment file:

```bash
cp -n .env.example .env

chmod 600 .env
```

Edit the file:

```bash
vim .env
```

Example HTTP deployment testing configuration:

```dotenv
CORS_ORIGINS=http://YOUR_SERVER_IP

PUBLIC_ORIGIN=http://YOUR_SERVER_IP

HISTORY_ENABLED=false
```

Retain other settings from the environment template.

### Step 6: Configure the Frontend

Enter the frontend directory:

```bash
cd ~/zero-to-tech/frontend
```

Check Node.js and npm:

```bash
node --version

npm --version
```

Create the production environment file:

```bash
cp -n .env.example .env.production
```

Edit the production configuration:

```bash
vim .env.production
```

For same-origin deployment through Nginx:

```dotenv
NEXT_PUBLIC_API_URL=http://YOUR_SERVER_IP
```

Do not append port 8000 when using the Nginx reverse proxy architecture.

The frontend API client appends the appropriate `/api/` endpoint paths.

### Step 7: Install Frontend Dependencies

```bash
npm ci
```

Run npm commands inside the `frontend/` directory, where the frontend `package.json` and `package-lock.json` are located.

Using `npm ci` provides a reproducible dependency installation based on the lock file.

### Step 8: Build the Frontend

```bash
npm run build
```

Next.js reads `.env.production` during the production build.

The project uses static export configuration:

```javascript
const nextConfig = {
    output: "export",
};

export default nextConfig;
```

The generated frontend files are stored in:

```text
frontend/out/
```

Verify the generated files:

```bash
ls -lh out/

ls -lh out/index.html
```

A separate long-running Next.js server is not required for this static export architecture.

### Step 9: Start the FastAPI Backend

```bash
cd ~/zero-to-tech/backend

source .venv/bin/activate
```

Start the backend:

```bash
python -m uvicorn main:app \
  --env-file .env \
  --no-proxy-headers \
  --host 127.0.0.1 \
  --port 8000
```

Unlike the local development environment, the deployment server does not use automatic code reloading.

The backend listens only on the internal loopback address.

### Step 10: Run the Backend in the Background

Stop the existing foreground backend using `Ctrl+C` before starting another process on the same port.

Start the backend using `nohup`:

```bash
cd ~/zero-to-tech/backend

nohup .venv/bin/python -m uvicorn main:app \
  --env-file .env \
  --no-proxy-headers \
  --host 127.0.0.1 \
  --port 8000 \
  >> backend.log 2>&1 &
```

The command consists of the following components:

| Component | Description |
|---|---|
| `nohup` | Allows the process to continue running after terminal disconnection under normal conditions. |
| `.venv/bin/python` | Uses the backend virtual environment. |
| `-m uvicorn` | Starts the Uvicorn application server. |
| `>> backend.log` | Appends standard output to a log file. |
| `2>&1` | Redirects standard error to the same log file. |
| `&` | Runs the process in the background. |

Monitor the backend logs:

```bash
tail -f backend.log
```

Check the running process:

```bash
ps aux | grep uvicorn
```

Check whether port 8000 is listening:

```bash
ss -lntp | grep ':8000'
```

The `nohup` method is suitable for deployment practice. A systemd service is recommended for long-term service management and automatic recovery.

### Step 11: Configure Nginx

Check whether Nginx is installed:

```bash
nginx -v
```

If Nginx is not installed:

```bash
sudo apt install nginx -y
```

Inspect the existing configuration:

```bash
sudo nginx -T
```

Back up the original site configuration before making changes:

```bash
sudo cp /etc/nginx/sites-available/default \
  /etc/nginx/sites-available/default.bak
```

Edit the existing configuration:

```bash
sudo vim /etc/nginx/sites-available/default
```

Example configuration for a dedicated deployment testing server:

```nginx
server {
    listen 80 default_server;
    listen [::]:80 default_server;

    server_name _;

    root /home/YOUR_USERNAME/zero-to-tech/frontend/out;
    index index.html;

    # Home page
    location = / {
        add_header Cache-Control "no-cache";
        try_files /index.html =404;
    }

    # Next.js static assets
    location /_next/static/ {
        add_header Cache-Control "public, max-age=31536000, immutable";
        try_files $uri =404;
    }

    # Disable History during deployment testing
    location ^~ /api/history {
        return 403;
    }

    # FastAPI reverse proxy
    location /api/ {
        proxy_pass http://127.0.0.1:8000;

        proxy_http_version 1.1;

        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $remote_addr;
        proxy_set_header X-Forwarded-Proto $scheme;

        add_header Cache-Control "no-store" always;
    }

    # Next.js static pages and route data
    location / {
        add_header Cache-Control "no-cache";
        try_files $uri $uri.html $uri/index.html =404;
    }

    error_page 404 /404.html;
}
```

Replace `YOUR_USERNAME` with the actual Linux username.

Ensure the Nginx worker has permission to read the generated static files without granting unnecessary access to private application files.

On a shared server, review existing virtual hosts before replacing the default configuration.

Validate the Nginx configuration:

```bash
sudo nginx -t
```

If validation succeeds, reload Nginx:

```bash
sudo systemctl reload nginx
```

Check the service status:

```bash
sudo systemctl status nginx --no-pager
```

### Step 12: Configure Cloud Firewall Rules

Configure inbound firewall rules in the cloud provider's management console.

| Port | Protocol | Purpose | Access |
|---|---|---|---|
| 22 | TCP | SSH | Restricted to trusted administrative IP addresses |
| 80 | TCP | HTTP | Deployment testing |
| 443 | TCP | HTTPS | Required for secure public deployment |
| 8000 | TCP | FastAPI | Internal only |
| 3000 | TCP | Next.js development | Not publicly exposed |

Because Nginx forwards API requests internally, port 8000 does not need to be exposed to the public internet.

### Step 13: Verify the Deployment

Test the frontend:

```bash
curl -I http://127.0.0.1/
```

```bash
curl -I http://127.0.0.1/dashboard
```

```bash
curl -I http://127.0.0.1/detective
```

Test the FastAPI backend directly:

```bash
curl -i http://127.0.0.1:8000/api/infections
```

Test the backend through Nginx:

```bash
curl -i http://127.0.0.1/api/infections
```

Expected response:

```text
HTTP/1.1 200 OK
Content-Type: application/json
```

Example demonstration response:

```json
[
    {
        "id": 1,
        "title": "COVID-19",
        "count": 120
    },
    {
        "id": 2,
        "title": "Influenza A",
        "count": 85
    },
    {
        "id": 3,
        "title": "Influenza B",
        "count": 45
    }
]
```

Open the deployed application in a browser:

```text
http://YOUR_SERVER_IP
```

Test page navigation, API requests, data visualization, symptom analysis, and error handling using synthetic or fictional data.

---

## 7. Environment Configuration

Environment variables separate application configuration from source code.

This allows the same application to run in different environments without modifying its core implementation.

### Environment Files

| File | Purpose | Version Control |
|---|---|---|
| `frontend/.env.example` | Frontend configuration template | Tracked |
| `frontend/.env.local` | Local frontend configuration | Ignored |
| `frontend/.env.production` | Deployment frontend configuration | Ignored |
| `backend/.env.example` | Backend configuration template | Tracked |
| `backend/.env` | Actual backend configuration | Ignored |

### Frontend Environment Variables

| Variable | Description |
|---|---|
| `NEXT_PUBLIC_API_URL` | Base URL used by the frontend API client. |

Local development:

```dotenv
NEXT_PUBLIC_API_URL=http://localhost:8000
```

HTTP deployment testing:

```dotenv
NEXT_PUBLIC_API_URL=http://YOUR_SERVER_IP
```

Future HTTPS deployment:

```dotenv
NEXT_PUBLIC_API_URL=https://YOUR_DOMAIN
```

Variables prefixed with `NEXT_PUBLIC_` are exposed to the frontend application.

Never store private credentials, secret keys, or authentication tokens in these variables.

Changes to frontend environment variables require a new production build:

```bash
npm run build
```

### Backend Environment Variables

The backend uses environment variables for application configuration, storage management, session security, retention policies, and rate limiting.

#### Application and Security

| Variable | Description |
|---|---|
| `CORS_ORIGINS` | Allowed frontend origins. |
| `PUBLIC_ORIGIN` | Expected public application origin. |
| `HISTORY_ENABLED` | Enables or disables the History feature. |
| `GERM_LAB_SECRET_KEY` | Private server-side secret used by History security mechanisms. |
| `COOKIE_SECURE` | Controls whether cookies require HTTPS. |
| `COOKIE_SAMESITE` | Controls cross-site cookie behavior. |

#### Database and Storage

| Variable | Description |
|---|---|
| `GERM_LAB_DB_PATH` | SQLite database location. |
| `GERM_LAB_BACKUP_DIR` | Database backup directory. |
| `HISTORY_MAX_RECORDS_PER_SESSION` | Maximum saved records per session. |
| `HISTORY_MAX_SESSIONS` | Maximum number of stored sessions. |
| `HISTORY_MAX_BODY_BYTES` | Maximum History request body size. |

#### Session and Retention

| Variable | Description |
|---|---|
| `SESSION_TTL_DAYS` | Session expiration period. |
| `HISTORY_RETENTION_DAYS` | Analysis history retention period. |
| `BACKUP_RETENTION_DAYS` | Database backup retention period. |
| `PURGE_INTERVAL_MINUTES` | Scheduled expired-data cleanup interval. |

#### Rate Limiting and Release Tracking

| Variable | Description |
|---|---|
| `HISTORY_SAVES_PER_HOUR` | Maximum permitted save requests per hour under the configured rate-limiting policy. |
| `HISTORY_NEW_SESSIONS_PER_HOUR` | Maximum permitted new sessions per hour. |
| `HISTORY_RATE_LIMIT_MAX_KEYS` | Maximum number of tracked rate-limit keys. |
| `GERM_LAB_RELEASE` | Application release identifier. |

Refer to `backend/.env.example` and `backend/config.py` for the authoritative configuration definitions and supported values.

### Example Backend Configuration

```dotenv
# Application and CORS
CORS_ORIGINS=http://localhost:3000,http://localhost:3005
PUBLIC_ORIGIN=http://localhost:3000

# History feature
HISTORY_ENABLED=false

# Database and storage
GERM_LAB_DB_PATH=var/germ_lab.db
GERM_LAB_BACKUP_DIR=var/backups

# Session and cookie configuration
SESSION_TTL_DAYS=30
COOKIE_SECURE=false
COOKIE_SAMESITE=lax

# Data retention
HISTORY_RETENTION_DAYS=30
BACKUP_RETENTION_DAYS=7
PURGE_INTERVAL_MINUTES=60

# Storage limits
HISTORY_MAX_RECORDS_PER_SESSION=100
HISTORY_MAX_SESSIONS=10000
HISTORY_MAX_BODY_BYTES=16384

# Rate limiting
HISTORY_SAVES_PER_HOUR=30
HISTORY_NEW_SESSIONS_PER_HOUR=10
HISTORY_RATE_LIMIT_MAX_KEYS=10000

# Release tracking
GERM_LAB_RELEASE=local-development
```

This example is intended for local development with History disabled.

Backend configuration changes require restarting the backend service.

### Local vs. Deployment Configuration

| Setting | Local Development | HTTP Deployment Testing |
|---|---|---|
| Frontend URL | `http://localhost:3000` | `http://YOUR_SERVER_IP` |
| Public API URL | `http://localhost:8000` | `http://YOUR_SERVER_IP` |
| Backend listener | `127.0.0.1:8000` | `127.0.0.1:8000` |
| Frontend environment file | `.env.local` | `.env.production` |
| Backend environment file | `.env` | `.env` |
| History | Disabled by default | Disabled |
| HTTPS | Not required for localhost | Required before public production use |

---

## 8. API Design

The backend exposes REST APIs for healthcare analytics, symptom extraction, educational medical knowledge, surveillance data, and research results.

### Example Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/infections` | Retrieve demonstration infection data. |
| POST | `/api/symptoms/analyze` | Analyze English symptom descriptions. |
| GET | `/api/knowledge/tests` | Retrieve educational testing information. |
| GET | `/api/knowledge/prevention` | Retrieve educational prevention information. |
| GET | `/api/research/covidpred` | Retrieve research-related information. |
| GET | `/api/surveillance/{endpoint}` | Retrieve surveillance analytics. |
| GET | `/api/research/lab/{section}` | Retrieve research lab results. |

The complete API contract can be inspected through FastAPI's interactive documentation:

```text
http://localhost:8000/docs
```

### Request Tracing

The application uses request identifiers to improve API traceability and debugging.

Request identifiers are transmitted using the `X-Request-ID` header.

They help associate frontend errors with backend requests and server logs.

Request identifiers are not authentication credentials or session tokens.

---

## 9. Data Engineering and Research

Germ Lab includes healthcare-oriented data processing, analytics, and research workflows.

### Data Processing Workflow

```mermaid
flowchart TD
    A[Source and Synthetic Data] --> B[Data Ingestion]
    B --> C[Data Validation]
    C --> D[Data Cleaning and Transformation]
    D --> E[Structured Datasets]
    E --> F[Analytical Processing]
    F --> G[API Services]
    G --> H[Interactive Dashboards]
    E --> I[Research Experiments]
    I --> J[Evaluation and Research Artifacts]
    J --> G
```

### Data Engineering Concepts

- Data ingestion and transformation.
- Structured healthcare datasets.
- Data quality validation.
- Reproducible analytical workflows.
- Data aggregation and filtering.
- API-based data delivery.
- Versioned research artifacts.
- Separation of data processing and presentation layers.

### Symptom Extraction

The Germ Detective module processes English natural language descriptions and identifies documented symptom information.

The extraction workflow is designed to distinguish between:

- Present symptoms.
- Reported absent symptoms.
- Uncertain symptoms.
- Unsupported or unknown information.

The module also provides educational information about recognized warning signs, testing, and prevention.

It does not provide a clinical diagnosis.

### Surveillance Analytics

The Symptom Watch module explores synthetic surveillance data, including:

- Documented symptom patterns.
- Laboratory-positive specimens.
- Time-based trends.
- Patient and specimen counts.
- Filtered analytical views.

### Research Lab

The Research Lab provides educational and exploratory research workflows:

- Data Explorer.
- Baseline Lab.
- Time Machine.
- Anomaly Lab.

Research results are experimental and should not be interpreted as validated clinical predictions or operational outbreak warnings.

---

## 10. Database and History Management

SQLite is used for the analysis history infrastructure.

The History design includes:

- Session-based data separation.
- Explicit user consent before saving analysis records.
- Optional storage of original user-entered text.
- Session expiration.
- Data retention and cleanup.
- Individual record deletion.
- Session history deletion.
- Request validation.
- Rate limiting.
- CSRF protection.
- Database backup and recovery considerations.

### Planned History Workflow

```mermaid
flowchart TD
    A[User Enters Symptoms] --> B[Symptom Analysis]
    B --> C[Display Analysis Result]
    C --> D{User Chooses to Save}
    D -->|No| E[No History Record Stored]
    D -->|Yes| F[Validate Consent and Session]
    F --> G[History Service]
    G --> H[SQLite Database]
    H --> I[View or Delete History]
```

History infrastructure is under development and security review.

The feature remains disabled in the deployment testing environment.

```dotenv
HISTORY_ENABLED=false
```

The production environment must not store real patient information or sensitive personal health data until the required privacy, security, retention, and recovery controls have been implemented and verified.

---

## 11. Testing and Quality Assurance

### Backend Testing

From the backend directory, activate the appropriate virtual environment and install the development dependencies:

```bash
python -m pip install -r requirements-dev.txt
```

Run the backend tests:

```bash
python -m pytest
```

### Frontend Testing

```bash
cd frontend

npm run
```

Inspect the available scripts in `package.json` and run the configured test command.

Verify the production build:

```bash
npm run build
```

### Deployment Testing

Deployment verification includes:

- Python dependency validation.
- Frontend dependency installation.
- Production build verification.
- Static page availability.
- JavaScript and CSS resource loading.
- Frontend navigation.
- Nginx configuration validation.
- Reverse proxy connectivity.
- API response validation.
- Browser runtime error inspection.
- Environment configuration verification.

Test results must be evaluated against the actual application version being deployed.

---

## 12. Deployment Troubleshooting

### Git Pull References a Deleted Branch

Example error:

```text
Your configuration specifies to merge with the ref
'refs/heads/nextjs-migration'
from the remote, but no such ref was fetched.
```

Check the current branch and working tree:

```bash
git branch -vv

git status
```

If the working tree is clean, switch to the deployment branch:

```bash
git switch main

git fetch --prune

git pull --ff-only origin main
```

### Python Virtual Environment Creation Fails

Example error:

```text
The virtual environment was not created successfully
because ensurepip is not available.
```

Install the corresponding Ubuntu Python virtual environment package:

```bash
sudo apt install python3.12-venv -y
```

Recreate the virtual environment.

### Python Package Download Timeout

Example error:

```text
ReadTimeoutError
```

Retry with a longer timeout:

```bash
python -m pip install -r requirements.txt \
  --timeout 120 \
  --retries 10
```

### npm EJSONPARSE Error

Example error:

```text
Invalid package.json:
Unexpected end of JSON input while parsing empty string.
```

Confirm that npm is being executed in the correct directory.

```bash
cd ~/zero-to-tech/frontend

ls -l package.json package-lock.json

npm ci
```

The frontend dependency configuration belongs to the `frontend/` directory.

### Nginx Page Navigation Issues

Inspect the active Nginx configuration:

```bash
sudo nginx -T
```

Ensure the static root points to:

```text
frontend/out/
```

Verify that exported HTML pages and Next.js route data can be served correctly.

Remove obsolete redirect rules when they no longer match the current application structure.

### Backend API Connection Failure

Check the backend process:

```bash
ss -lntp | grep ':8000'
```

Test the backend directly:

```bash
curl -i http://127.0.0.1:8000/api/infections
```

Test the Nginx reverse proxy:

```bash
curl -i http://127.0.0.1/api/infections
```

Inspect the logs:

```bash
tail -n 50 backend.log
```

```bash
sudo tail -n 50 /var/log/nginx/error.log
```

### JavaScript Secure Context Compatibility

A known issue encountered during HTTP deployment testing is:

```text
crypto.randomUUID is not a function
```

The browser's `crypto.randomUUID()` API requires a secure context.

Localhost is generally treated as a trustworthy context, while an ordinary public HTTP IP address is not.

Verify the browser environment using Chrome DevTools:

```javascript
window.isSecureContext
```

```javascript
typeof crypto.randomUUID
```

Planned resolution:

- Review frontend UUID generation.
- Implement and test a compatible request ID generation utility.
- Configure HTTPS for secure deployment.
- Verify behavior in both local and deployed browser environments.

Do not disable browser security protections to bypass this issue.

---

## 13. Updating the Deployed Application

The deployment workflow follows a Git-based update process.

```mermaid
flowchart LR
    A[Local Development] --> B[Code Review]
    B --> C[Automated Tests]
    C --> D[Git Commit]
    D --> E[GitHub]
    E --> F[Remote Git Pull]
    F --> G[Build and Restart as Required]
    G --> H[Deployment Verification]
```

After reviewed changes have been pushed to the deployment branch:

```bash
cd ~/zero-to-tech

git status

git pull --ff-only origin main
```

If frontend dependencies have changed:

```bash
cd frontend

npm ci
```

Rebuild the frontend:

```bash
npm run build
```

If backend dependencies have changed:

```bash
cd ~/zero-to-tech/backend

source .venv/bin/activate

python -m pip install -r requirements.txt
```

If backend code or configuration has changed, restart the existing backend process using the appropriate process management method.

Do not start duplicate backend processes on port 8000.

If Nginx configuration has changed:

```bash
sudo nginx -t && sudo systemctl reload nginx
```

Perform deployment verification after every update.

---

## 14. Security and Privacy

The project follows the principle of separating public-facing services from internal application services.

### Security Considerations

- Keep the backend bound to `127.0.0.1`.
- Use Nginx as the public-facing reverse proxy.
- Avoid exposing unnecessary network ports.
- Restrict SSH access to trusted sources.
- Keep environment files and private keys out of Git.
- Never place secrets in frontend environment variables.
- Use HTTPS before public production deployment.
- Keep dependencies and operating system packages updated.
- Review application logs for sensitive information.
- Validate incoming API requests.
- Apply rate limiting where appropriate.
- Use explicit consent for personal data storage.
- Keep History disabled until security acceptance is complete.

### Data Privacy

This repository is a personal educational portfolio project.

Synthetic data, fictional symptom descriptions, and appropriately sourced public datasets should be used for development and demonstration.

Real patient records, hospital credentials, identifiable medical information, and private institutional datasets must not be committed to the repository or used in public demonstrations.

---

## 15. Current Project Status

### Verified Deployment Milestones

- [x] GitHub repository synchronization.
- [x] Remote Linux server access through SSH.
- [x] Python virtual environment creation.
- [x] Backend dependency installation.
- [x] Frontend dependency installation.
- [x] Local and deployment environment configuration files.
- [x] Next.js production build.
- [x] Static website export.
- [x] FastAPI backend startup.
- [x] Nginx static website hosting.
- [x] Nginx reverse proxy configuration.
- [x] HTTP 200 response for frontend pages.
- [x] HTTP 200 response for the demonstration API through Nginx.
- [x] Browser navigation between application pages.

### Work in Progress

- [ ] HTTP request ID compatibility correction.
- [ ] Complete browser-based API integration verification.
- [ ] Complete frontend data visualization verification.
- [ ] Background backend process persistence verification.
- [ ] History frontend integration and acceptance testing.
- [ ] History privacy and security validation.
- [ ] HTTPS configuration.
- [ ] Systemd service configuration.
- [ ] Automated deployment workflow.
- [ ] Full production security acceptance.

The application is currently a deployment-tested educational prototype rather than a production-ready clinical platform.

---

## 16. Future Roadmap

### Application Development

- Complete consent-based analysis history.
- Improve session management and privacy controls.
- Improve frontend error handling.
- Expand automated regression testing.
- Improve accessibility and responsive design.

### Data Engineering

- Develop reproducible ETL and ELT pipelines.
- Improve dataset versioning and metadata management.
- Expand data quality validation.
- Explore workflow orchestration.
- Explore analytical warehouse and lakehouse architectures.
- Improve research artifact reproducibility.

### DevOps and Infrastructure

- Configure HTTPS and TLS certificates.
- Configure systemd for persistent backend services.
- Introduce Docker-based deployment.
- Develop CI/CD pipelines using GitHub Actions.
- Implement structured logging and monitoring.
- Improve deployment rollback procedures.
- Develop database backup and recovery verification.

These items represent planned improvements rather than currently implemented capabilities.

---

## 17. Learning Outcomes

Through the development and deployment of Germ Lab, this project demonstrates practical experience in:

### Software Engineering

- Frontend and backend separation.
- REST API development.
- Application configuration management.
- Database design.
- Session management.
- Version control.
- Automated testing.
- Debugging and troubleshooting.

### Data Engineering

- Healthcare data transformation.
- Structured dataset management.
- Data quality validation.
- Analytical data processing.
- API-based data distribution.
- Reproducible research workflows.

### Cloud Deployment

- Linux server administration.
- SSH remote access.
- Python virtual environment management.
- Dependency management.
- Static frontend builds.
- Nginx reverse proxy configuration.
- Cloud firewall configuration concepts.
- Background process management.
- Environment-specific configuration.
- Deployment troubleshooting.

---

## 18. About This Project

Germ Lab is an independent learning and portfolio project that brings together healthcare analytics, data engineering, software development, and cloud infrastructure.

The project was developed to strengthen practical engineering skills and explore how healthcare data can be transformed into accessible, interactive, and reproducible analytical applications.

It also serves as a foundation for continued learning in data engineering, healthcare technology, machine learning research, and production-oriented software development.

---

## Disclaimer

Germ Lab is provided for educational, demonstration, and research purposes only.

The application is not a medical device, clinical diagnostic system, or validated disease prediction platform.

No clinical decisions should be made based solely on its output.
