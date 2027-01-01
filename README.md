# Test Automation Framework

A comprehensive QA automation framework for a containerized full-stack web application. It combines black-box UI and API testing, performance testing, CI quality gates, and an artifact-based quality score to make both test execution and QA assessment repeatable.

Run the test suite in the Docker test-runner container or directly on your host against the application exposed on localhost. GitHub Actions runs the same core test gates and publishes their reports and quality-score artifacts.

## Overview

This repository demonstrates a QA process for a full-stack web application deployed in isolated Docker environments. It validates and reports:

- Contract and REST API validation using OpenAPI/Swagger-driven testing
- End-to-end user flows using Selenium UI automation
- Application performance under load using JMeter load testing
- Test execution and reporting with Pytest and Allure
- Artifact-based QA assessment with a black-box quality score, shown in CI summaries and retained as workflow artifacts
- Local host execution or an isolated Docker test-runner environment

## Tech Stack

| Technology | Category | Purpose |
| :--- | :--- | :--- |
| Pytest | Test runner | Orchestrates test execution and integration with fixtures |
| Selenium | UI automation | Automates browser interactions for E2E validation |
| Schemathesis | API testing | Generates property-based API tests from OpenAPI specs |
| SQLAlchemy | Database toolkit | Manages database engines and sessions and executes SQL queries |
| Docker | Environment orchestration | Runs the app and dependencies in isolated containers |
| Taurus | Orchestration | Coordinates and executes JMeter test plans with configurable load profiles and reusable test configuration |
| JMeter | Load testing | Generates realistic user traffic and measures application performance under load |
| Allure | Reporting | Produces rich HTML reports for test outcomes |


## Test Scope

- Property-based API testing using Schemathesis against the backend Swagger/OpenAPI schema
- End-to-end UI validation for user journeys and critical flows
- Load testing with JMeter to measure application performance and identify bottlenecks
- A QA process that calculates an auditable quality score from available test and runtime artifacts; the score is decision support, not a release gate
- CI-friendly execution with headless browser support and report generation
- Visual debugging support using VNC for local and remote development workflows



## Environment Setup for GitHub Actions CI

The workflow creates a root `.env` file before starting the Docker Compose environment. `GHCR_PAT` is required to authenticate to GitHub Container Registry and pull the backend and frontend images.

Configure these GitHub Actions secrets as needed; each has a fallback:

- `POSTGRES_DB` (`db_test`)
- `POSTGRES_USER` (`db_test`)
- `POSTGRES_PASSWORD` (`strong-database-password`)
- `SECRET_KEY` (`test_secret_1234567`)
- `DJANGO_ADMIN_USER` (`test_admin`)
- `DJANGO_ADMIN_EMAIL` (`test_admin@local.local`)
- `DJANGO_ADMIN_PASSWORD` (`test_admin_pass_1234567`)

These GitHub Actions variables are also optional:

- `BACKEND_HOST` (`http://localhost:8000`)
- `FRONTEND_HOST` (`http://localhost:3000`)
- `ALLOWED_HOSTS` (`localhost,127.0.0.1`)
- `REACT_APP_FRONTEND_HOST` (`http://localhost:3000`)

Database host and port are set to `postgres:5432` inside the Compose network. The test runner also gets its API, UI, Mailpit, browser, and database endpoints from the Compose service configuration; they are not GitHub Actions variables.

The workflow runs functional smoke and system-integration contract suites on pushes, pull requests, and manual runs. Regression tests run on manual runs and pushes to the default branch; the scheduled trigger is currently disabled in the workflow. JMeter load testing runs on default-branch pushes and, after regression, on manual runs when `run_load_test` is enabled. Each test gate calculates a quality score from its available artifacts and publishes it in the workflow summary; score generation does not gate test jobs. The smoke, contract, and regression jobs upload Allure reports, and the performance job uploads its JMeter report. Jobs upload Docker diagnostics when they fail.

## Environment Setup

The recommended setup runs pytest and the application in Docker. This keeps test dependencies and service URLs consistent with CI. Running pytest directly on the host is an optional alternative for local debugging.

### Recommended: Docker test-runner

Install Docker Engine with the Compose plugin and Git. The test-runner image includes Python, Chrome, Java, JMeter, and Allure CLI; these tools do not need to be installed on the host for Docker-based tests. The image targets `linux/amd64`, so Docker may use emulation on ARM hosts.

#### Docker `.env`

Create a root `.env` file for Docker Compose. Set the database and administrator credentials you want the test application to use:

```env
# On Linux, use the values from `id -u` and `id -g` to avoid root-owned output files.
LOCAL_UID=1000
LOCAL_GID=1000

# Optional(Default values set in docker-compose.yml)
POSTGRES_DB=db_test
POSTGRES_USER=db_test
POSTGRES_PASSWORD=strong-database-password
SECRET_KEY=replace-with-a-local-test-secret
DJANGO_ADMIN_USER=test_admin
DJANGO_ADMIN_EMAIL=test_admin@local.local
DJANGO_ADMIN_PASSWORD=replace-with-a-local-test-password


```

Compose provides defaults for the other application and mock OAuth2 settings. The test-runner receives its API, UI, database, Mailpit, and mock OAuth2 URLs from Compose using service names; do not set `TEST_API_BASE_URL`, `TEST_UI_BASE_URL`, or `MAILPIT_HOST` to localhost for this mode. Keep `.env` out of version control and do not reuse production credentials.

If the application images are private, authenticate to GitHub Container Registry with a token that can read the packages:

```bash
read -s -p "GitHub token: " GITHUB_TOKEN; echo
echo "$GITHUB_TOKEN" | docker login ghcr.io -u GITHUB_USERNAME --password-stdin
unset GITHUB_TOKEN
```

Build and start the full environment, then open a shell in the test-runner:

```bash
docker compose --profile test up -d --build
docker compose --profile test exec test-runner bash
```

The runner waits for its dependent services before accepting test commands. From `/workspace`, run pytest, for example:

```bash
pytest tests/system -m "functional and smoke" --mobile=false --strict-markers
```

The repository also includes a VS Code Dev Container configuration for this same Docker setup. Install the **Dev Containers** extension and select **Dev Containers: Reopen in Container** to use VS Code's Testing panel, **Debug Test**, and the configured pytest debugger. No host Python environment is needed.

### Optional: host-local test runner

Use this option when you want to debug pytest or Selenium directly on your computer. Docker is still required for PostgreSQL, Mailpit, the application, and the mock OAuth2 server. Install Docker Engine with the Compose plugin, Git, Python 3.11, and Chrome for UI tests. Java and JMeter are needed only for performance tests; Allure CLI is needed only to generate a browsable HTML report.

#### Host-local `.env`

Create or adjust the root `.env` with the same database and administrator credentials as the Docker setup, plus host-published service URLs. Set `UI_HEADLESS=false` to see the local Chrome window:

```env
POSTGRES_DB=db_test
POSTGRES_USER=db_test
POSTGRES_PASSWORD=strong-database-password
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
SECRET_KEY=replace-with-a-local-test-secret
DJANGO_ADMIN_USER=test_admin
DJANGO_ADMIN_EMAIL=test_admin@local.local
DJANGO_ADMIN_PASSWORD=replace-with-a-local-test-password

BACKEND_HOST=http://127.0.0.1:8000
FRONTEND_HOST=http://127.0.0.1:3000
REACT_APP_FRONTEND_HOST=http://localhost:3000
MOCK_OAUTH2_SERVER_URL=http://127.0.0.1:8090

TEST_API_BASE_URL=http://127.0.0.1:8000/
TEST_API_ADMIN_USERNAME=test_admin
TEST_API_ADMIN_PASSWORD=replace-with-a-local-test-password
TEST_UI_BASE_URL=http://127.0.0.1:3000/
MAILPIT_HOST=http://127.0.0.1:8025
UI_BROWSER=chrome
UI_HEADLESS=false
MOBILE=false

VUSERS=2
RAMPUP=3s
HOLDFOR=20s
```

Start the application services without starting the test-runner container:

```bash
docker compose --profile test up -d postgres mailpit mock-oauth2-server backend frontend
```

Create a Python environment, install the requirements, then run tests from the repository root:

```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt

pytest tests/system/api/intern/test_create_pydantic_models.py \
  --alluredir=allure-results-preparation --strict-markers
pytest tests/system -m "functional and smoke" --mobile=false --strict-markers
```

Wait for the application and supporting services to be ready before running pytest. Tests load settings from the root `.env`. Stop the Docker services with `docker compose --profile test down` when finished.

### Pytest CLI overrides

CLI flags take precedence over corresponding environment variables.

| Environment variable | Pytest CLI option |
| :--- | :--- |
| `TEST_API_BASE_URL` | `--api-base-url` |
| `TEST_API_ADMIN_USERNAME` | `--api-admin-username` |
| `TEST_API_ADMIN_PASSWORD` | `--api-admin-password` |
| `UI_BROWSER` | `--ui-browser` |
| `UI_HEADLESS` | `--ui-headless` |
| `TEST_UI_BASE_URL` | `--ui-base-url` |
| `MAILPIT_HOST` | `--api-mailpit-host` |
| `MOBILE` | `--mobile` |
| `VUSERS` | `--vusers` |
| `RAMPUP` | `--rampup` |
| `HOLDFOR` | `--holdfor` |
| `POSTGRES_DB` | `--postgres_db` |
| `POSTGRES_USER` | `--postgres_user` |
| `POSTGRES_PASSWORD` | `--postgres_password` |

Use `--use-mock-client` to force the shared API client to use the mock client. For mock token authentication, set `TEST_API_USERNAME` and `TEST_API_PASSWORD` to the expected credentials.

Example:

```bash
pytest -m "system and functional" \
  --api-base-url=http://127.0.0.1:8000 \
  --api-admin-username=admin \
  --api-admin-password=secret \
  --ui-browser=chrome \
  --ui-headless=true \
  --ui-base-url=http://127.0.0.1:3000
```

This is useful when you want to run the same suite against a different environment without changing the project `.env` file.

## Test Organization and Markers

Test cases are grouped by test level first, then by execution surface:

- `tests/system/api/test_cases` and `tests/system/ui/test_cases` cover system-level functional behavior.
- `tests/system/performance` contains load-test configuration and preparation; its pytest preparation test is classified as non-functional system testing.
- `tests/system/api/test_cases/user_management/contract` contains API contract checks marked as system-integration tests. They remain with the API suite to retain API-scoped fixtures.

API and UI describe how the system is accessed, not test levels. Pytest markers
classify independent dimensions: `component`, `component_integration`,
`system_integration`, `system`, and `acceptance` for level; `functional` and
`non_functional` for test type; and
`smoke` and `regression` for cross-cutting selection. Only assign levels that
are supported by the test's intent; the current suite does not yet contain
component or acceptance tests. The `prepare_pydantic_models` marker remains
only for the internal model-generation helper.

## Running Functional Testing

Run the gates in the same order as the CI quality pipeline. Open a test-runner shell first:

```bash
docker compose --profile test exec test-runner bash
```

### Generate Pydantic API models

Run this preparation step before each functional gate:

```bash
pytest tests/system/api/intern/test_create_pydantic_models.py \
  --alluredir=allure-results-preparation --strict-markers
```

### 1. Functional smoke gate

```bash
pytest tests/system -m "functional and smoke" --mobile=false --strict-markers
```

This is the first CI gate and provides a fast check of the most important functional flows.

### 2. System-integration contract gate

```bash
pytest tests/system/api/test_cases/user_management/contract \
  -m "system_integration and functional" --mobile=false --strict-markers
```

This gate validates API contracts and system-integration behavior after the smoke gate succeeds.

### 3. Functional regression gate

```bash
pytest tests/system -m "functional and regression" --mobile=false --strict-markers
```

This gate runs the broader functional regression suite after the earlier gates. In CI it is enabled for manual runs and pushes to the default branch.

### Additional targeted runs

Run API or UI tests directly only when investigating or developing outside the CI gate sequence:

```bash
# API functional tests
pytest tests/system/api/test_cases -m "functional" --mobile=false --strict-markers

# UI functional tests
pytest tests/system/ui/test_cases -m "functional" --mobile=false --strict-markers
```

### Test Reporting with Allure

Pytest writes Allure results to `allure-results/` at the repository root. Generate a static report:

```bash
allure generate allure-results -o allure-report --clean
```

To view it without installing tools on the host, exit the shell and serve the generated report from the runner:

```bash
LOCAL_UID="$(id -u)" LOCAL_GID="$(id -g)" \
  docker compose --profile test run --rm --service-ports test-runner \
  python3 -m http.server 8001 --directory allure-report
```

Open `http://localhost:8001` in your browser.
## Running Non-Functional Testing

The load test configuration requires the following parameters to be defined:

- `concurrency`: number of concurrent virtual users (VUSERS in env file)
- `ramp-up`: duration required to reach the target concurrency level (RAMPUP in env file)
- `hold-for`: duration for which the target load is sustained (HOLDFOR in env file)
- TEST_API_BASE_URL in env file

```bash
#Start performance test
python -m bzt \
  -o settings.artifacts-dir="tests/jmeter-report" \
  -o modules.jmeter.path="$JMETER_HOME/bin/jmeter" \
  tests/system/performance/taurus_test_suite.yml
```



## Test Reporting JMeter

```bash
"$JMETER_HOME/bin/jmeter" -g "tests/jmeter-report/kpi.jtl" -o tests/jmeter-report/html
```

To view the report, exit the runner shell and start a server with its port published:

```bash
LOCAL_UID="$(id -u)" LOCAL_GID="$(id -g)" \
  docker compose --profile test run --rm --service-ports test-runner \
  python3 -m http.server 8001 --directory tests/jmeter-report
```

Open `http://localhost:8001/html/index.html`.

## DB Postgres

```
# see available docker container
docker ps

# connect to postgres in docker
docker exec -it <docker name> sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB"'

# connect to postgres on localhost
psql -h localhost -p 5432 -U "$POSTGRES_USER" -d "$POSTGRES_DB"

```


## Visual Debugging with VNC

This optional workflow runs UI tests with a visible browser. The Docker test runner uses headless Chrome by default; its image also includes Xvfb and VNC tools for visible runs.

For local debugging, you can run UI tests with a visible browser window by exposing the virtual desktop.

For VS Code debugging, install the **Python**, **Python Debugger**, and **Pylance** extensions.

### 1) Rebuild the test runner if needed

```bash
docker compose build test-runner
```
### 2)  Start VNC Desktop
```
# Start VNC desktop 
./scripts/start_vnc_desktop.sh

# Stop VNC desktop (when needed)
./sripts/close_vnc_desktop.sh
```

### 2) Run the visible UI tests

```bash
pytest tests/system/ui/test_cases -m "system and functional" --ui-headless false
```

The script starts a virtual desktop on display `:99` if one is not already running. In VS Code, open the forwarded port at:

```text
http://localhost:6080/vnc.html
```

Click **Connect** to view the browser. The VNC server uses the Xvfb display, so the startup script ignores any inherited `WAYLAND_DISPLAY` setting. Outside the Dev Container, publish or forward port `6080` to access noVNC.

### Open JMeter GUI with VNC
```bash
export DISPLAY=:99
export JMETER_HOME=/opt/apache-jmeter-5.6.3
export PATH="$JMETER_HOME/bin:$PATH"
jmeter
```
or use: __./scripts/start_jmeter_in_vnc.sh__

## VS Code Configuration Tips

1. When reopened in the Dev Container, VS Code uses `/usr/local/bin/python` from the test-runner image. If needed, use `Python: Select Interpreter` and choose that interpreter.

2. Disable preview tab behavior for files:
   - Press `Ctrl+Shift+P`
   - Open `Preferences: Open User Settings (JSON)`
   - Add:

```json
{
  "workbench.editor.enablePreview": false,
  "workbench.editor.enablePreviewFromQuickOpen": false
}
```

## Black-Box Quality Score

The score is an auditable 0–100 summary of external test and runtime artifacts. It does not read application source, coverage, diffs, or static-analysis results. The `QualityScore` class in `tests/utility/quality_score/quality_score.py` owns the configured weights and calculates/writes versioned JSON and Markdown reports under `artifacts/`. The command-line interface is in `tests/utility/quality_score/main.py` and uses this class with the default model.

The CI workflow calculates a score for each functional gate and a separate score for the performance run when it executes. Reports are added to the GitHub Actions summary and uploaded with the other quality artifacts. Score generation is informational and does not change the existing test-gate exit codes or act as a release gate.

### Model

| Signal | Configured weight | Inputs |
|---|---:|---|
| Risk-weighted functional pass rate | 35% | JUnit XML test outcomes and marker properties |
| Contract/integration integrity | 20% | JUnit cases marked `contract`, in a `/contract/` path, or from the contract suite |
| Latency/SLA compliance | 15% | JSON observations and thresholds, optionally measured from a JMeter JTL CSV |
| Stability/flakiness | 15% | JUnit skips/retry annotations and, when available, prior-run functional score |
| External security/posture | 15% | JSON DAST/security findings and checks |

Only signals supported by supplied artifacts are scored; remaining configured weights are normalized across present signals and both `signals_used` and `signals_missing` are recorded. No usable signals produces `UNASSESSED`, not an invented zero. Grade bands are A (90–100), B (80–89), C (70–79), D (60–69), and F (below 60).

Functional and contract pass rates weight each evaluated test by tier: `p0`/`smoke` = 4, `p1` = 2, all other tests (including `regression`) = 1. Skipped tests are excluded from pass-rate denominators but reduce stability. A detected retry/flaky case reduces stability as well. If a previous score is supplied, variation in functional score between the two runs further reduces stability; longer histories can be supplied by external tooling, but are not inferred.

SLA JSON uses `thresholds` and `observations` objects. Supported comparable metrics are `p95_ms`, `p99_ms`, `http_5xx_rate`, and `timeout_rate`; latency thresholds are milliseconds and rates are fractions from 0 to 1. JMeter percentiles use the nearest-rank method. The performance workflow looks for `quality/sla-thresholds.json`; a JMeter `kpi.jtl` CSV supplies observations for these metrics. When no explicit SLA thresholds are configured, measured JMeter observations are included in the report but no SLA score is inferred. Security JSON uses `findings` (each with `severity`: `critical`, `high`, `medium`, `low`, or informational `info`) and/or `checks` (each with `name`/optional `category` and `status`: `pass` or `fail`). The scorer also understands standard ZAP JSON and Nuclei JSON/JSONL findings. Findings are penalized by severity; failed checks are also penalized.

### Blockers and waivers

A failed `p0`/`smoke` test, failed contract test, failed auth/contract security check, or critical external finding caps the score at 40 and sets `RELEASE_BLOCKED`, regardless of the weighted score. Score generation does not change pytest or other existing quality-gate exit codes; score-based gating is not enabled by this workflow.

There is no automatic waiver mechanism. Any exception must be recorded with its owner, affected test/finding, rationale, approver, and an explicit UTC expiry date in the change/release record. Expired exceptions are no longer valid and must be removed or re-approved; the underlying artifact and blocker remain visible in the score.

### Pytest marker conventions

The repository currently defines `smoke` and `regression` alongside scope/behavior markers such as `functional` and `system_integration`. Use `smoke` for short, release-critical journeys; use `p0`/`p1` for explicit criticality where needed; use `regression` for broader regression coverage; `contract` for checks whose principal assertion is API/schema/integration compatibility; and `auth` for authentication/authorization checks. Markers are written to JUnit properties by the root pytest configuration hook. Keep marker names registered in `pytest.ini` and ensure targeted CI suites actually execute them.

### Interpretation limits

This is a decision-support summary, not proof of defect-free behavior or a substitute for human release approval. `NO_HARD_BLOCKER` means no configured blocker was detected; it is not an approval or score-based gate. Scores reflect only the artifacts supplied to the run; missing artifacts are explicitly omitted, and stale/incomplete scans, test selection, nondeterminism, and environment fidelity can distort results. Security scoring recognizes reported external findings/checks, not unreported vulnerabilities. SLA quality can only be assessed against explicit thresholds. JUnit identifiers shown in reports are test names, not reliably extracted production endpoint telemetry. Baseline comparison is informative and does not itself gate a release.


## License

This project is licensed under the MIT License.
