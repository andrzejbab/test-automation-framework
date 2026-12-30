# Black-Box Quality Score

The score is an auditable 0–100 summary of external test and runtime artifacts. It does not read application source, coverage, diffs, or static-analysis results. The `QualityScore` class in `tests/utility/quality_score/quality_score.py` owns the configured weights and calculates/writes versioned JSON and Markdown reports under `artifacts/`. The command-line interface is in `tests/utility/quality_score/main.py` and uses this class with the default model.

## Model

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

## Blockers and waivers

A failed `p0`/`smoke` test, failed contract test, failed auth/contract security check, or critical external finding caps the score at 40 and sets `RELEASE_BLOCKED`, regardless of the weighted score. Score generation does not change pytest or other existing quality-gate exit codes; score-based gating is not enabled by this workflow.

There is no automatic waiver mechanism. Any exception must be recorded with its owner, affected test/finding, rationale, approver, and an explicit UTC expiry date in the change/release record. Expired exceptions are no longer valid and must be removed or re-approved; the underlying artifact and blocker remain visible in the score.

## Pytest marker conventions

The repository currently defines `smoke` and `regression` alongside scope/behavior markers such as `functional` and `system_integration`. Use `smoke` for short, release-critical journeys; use `p0`/`p1` for explicit criticality where needed; use `regression` for broader regression coverage; `contract` for checks whose principal assertion is API/schema/integration compatibility; and `auth` for authentication/authorization checks. Markers are written to JUnit properties by the root pytest configuration hook. Keep marker names registered in `pytest.ini` and ensure targeted CI suites actually execute them.

## Interpretation limits

This is a decision-support summary, not proof of defect-free behavior or a substitute for human release approval. `NO_HARD_BLOCKER` means no configured blocker was detected; it is not an approval or score-based gate. Scores reflect only the artifacts supplied to the run; missing artifacts are explicitly omitted, and stale/incomplete scans, test selection, nondeterminism, and environment fidelity can distort results. Security scoring recognizes reported external findings/checks, not unreported vulnerabilities. SLA quality can only be assessed against explicit thresholds. JUnit identifiers shown in reports are test names, not reliably extracted production endpoint telemetry. Baseline comparison is informative and does not itself gate a release.
