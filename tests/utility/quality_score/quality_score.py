#!/usr/bin/env python3
"""Calculate an auditable, artifact-only release quality score."""

from __future__ import annotations

import csv
import json
import math
import re
import statistics
import xml.etree.ElementTree as ET
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping


DEFAULT_WEIGHTS = {
    "functional": 0.35,
    "contract": 0.20,
    "sla": 0.15,
    "stability": 0.15,
    "security": 0.15,
}
GRADE_BANDS = ((90, "A"), (80, "B"), (70, "C"), (60, "D"), (0, "F"))
SEVERITY_PENALTIES = {
    "critical": 100,
    "high": 25,
    "medium": 5,
    "low": 1,
    "info": 0,
    "informational": 0,
}


class QualityScore:
    """Calculate and write quality reports using one configured scoring model."""

    def __init__(self, weights: Mapping[str, float] | None = None) -> None:
        configured_weights = dict(weights) if weights is not None else dict(DEFAULT_WEIGHTS)
        if set(configured_weights) != set(DEFAULT_WEIGHTS):
            raise ValueError(
                f"weights must define exactly these signals: {', '.join(DEFAULT_WEIGHTS)}"
            )
        if any(
            isinstance(value, bool)
            or not isinstance(value, (int, float))
            or not math.isfinite(value)
            or value < 0
            for value in configured_weights.values()
        ):
            raise ValueError("weights must be finite, non-negative numbers")
        if not any(configured_weights.values()):
            raise ValueError("at least one weight must be greater than zero")
        self.weights = configured_weights

    def calculate(
        self,
        junit_paths: list[Path],
        suite: str | None = None,
        sla_path: Path | None = None,
        jtl_path: Path | None = None,
        security_path: Path | None = None,
        previous_path: Path | None = None,
        environment: str = "unspecified",
        target_label: str = "unspecified",
        run_id: str | None = None,
    ) -> dict[str, Any]:
        return self._calculate_score(
            junit_paths=junit_paths,
            suite=suite,
            sla_path=sla_path,
            jtl_path=jtl_path,
            security_path=security_path,
            previous_path=previous_path,
            environment=environment,
            target_label=target_label,
            run_id=run_id,
        )

    def render_markdown(self, result: dict[str, Any]) -> str:
        return self._render_markdown(result)

    def write_reports(
        self, result: dict[str, Any], output_dir: Path
    ) -> tuple[Path, Path]:
        output_dir.mkdir(parents=True, exist_ok=True)
        json_path = output_dir / "quality-score.json"
        markdown_path = output_dir / "quality-score.md"
        json_path.write_text(
            json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8"
        )
        markdown_path.write_text(self.render_markdown(result), encoding="utf-8")
        return json_path, markdown_path

    def _number(self, value: Any) -> float | None:
        try:
            result = float(value)
        except (TypeError, ValueError):
            return None
        return result if math.isfinite(result) else None


    def _read_json(self, path: Path | None) -> dict[str, Any] | None:
        if path is None:
            return None
        with path.open(encoding="utf-8") as stream:
            value = json.load(stream)
        if not isinstance(value, dict):
            raise ValueError(f"{path} must contain a JSON object")
        return value


    def _read_security(self, path: Path | None) -> dict[str, Any] | None:
        if path is None:
            return None
        text = path.read_text(encoding="utf-8")
        try:
            value = json.loads(text)
        except json.JSONDecodeError:
            value = [json.loads(line) for line in text.splitlines() if line.strip()]
        if isinstance(value, list):
            return {"findings": value}
        if not isinstance(value, dict):
            raise ValueError(f"{path} must contain a JSON object or findings array")
        return value


    def _markers(self, testcase: ET.Element) -> set[str]:
        for prop in testcase.findall("./properties/property"):
            if prop.get("name") in {"markers", "pytest_markers"}:
                return {
                    marker.strip().lower()
                    for marker in (prop.get("value") or "").split(",")
                    if marker.strip()
                }
        return set()


    def _tier_weight(self, markers: set[str]) -> float:
        if "p0" in markers or "smoke" in markers:
            return 4.0
        if "p1" in markers:
            return 2.0
        return 1.0


    def _test_name(self, testcase: ET.Element) -> str:
        classname = testcase.get("classname", "")
        name = testcase.get("name", "unnamed test")
        return f"{classname}::{name}" if classname else name

    def _percentile(self, values: list[float], percent: float) -> float:
        index = max(0, math.ceil(percent * len(values)) - 1)
        return values[index]

    def _parse_junit(self, paths: list[Path], suite: str | None = None) -> dict[str, Any]:
        tests: list[dict[str, Any]] = []
        for path in paths:
            root = ET.parse(path).getroot()
            for case in root.iter("testcase"):
                name = self._test_name(case)
                markers = self._markers(case)
                if suite == "contract":
                    markers.add("contract")
                is_contract = (
                    "contract" in markers
                    or "/contract/" in f"/{name.replace('.', '/')}/"
                    or "\\contract\\" in name.lower()
                )
                error = case.find("error") is not None
                failure = case.find("failure") is not None
                skipped = case.find("skipped") is not None
                flaky = (
                    case.find("flakyFailure") is not None
                    or case.find("flakyError") is not None
                    or any(
                        prop.get("name") in {"rerun", "reruns", "retry"}
                        and (self._number(prop.get("value")) or 0) > 0
                        for prop in case.findall("./properties/property")
                    )
                )
                tests.append(
                    {
                        "name": name,
                        "markers": markers,
                        "status": (
                            "error"
                            if error
                            else "failed"
                            if failure
                            else "skipped"
                            if skipped
                            else "passed"
                        ),
                        "flaky": flaky,
                        "contract": is_contract,
                        "weight": self._tier_weight(markers),
                    }
                )

        counts = Counter(test["status"] for test in tests)
        passed_weight = sum(t["weight"] for t in tests if t["status"] == "passed")
        failed_weight = sum(
            t["weight"] for t in tests if t["status"] in {"failed", "error"}
        )
        evaluated_weight = passed_weight + failed_weight
        contract_tests = [t for t in tests if t["contract"]]
        contract_passed = sum(t["weight"] for t in contract_tests if t["status"] == "passed")
        contract_evaluated = sum(
            t["weight"] for t in contract_tests if t["status"] != "skipped"
        )
        auth_terms = re.compile(
            r"(?:^|[^a-z])(?:auth|authentication|authorization|authz|login|logout|token)(?:[^a-z]|$)"
        )
        return {
            "tests": tests,
            "counts": dict(counts),
            "total": len(tests),
            "passed": counts["passed"],
            "failed": counts["failed"],
            "skipped": counts["skipped"],
            "functional_rate": (
                passed_weight / evaluated_weight if evaluated_weight else None
            ),
            "contract_count": len(contract_tests),
            "contract_rate": contract_passed / contract_evaluated if contract_evaluated else None,
            "flaky_count": sum(t["flaky"] for t in tests),
            "failed_names": [
                t["name"]
                for t in sorted(
                    (t for t in tests if t["status"] in {"failed", "error"}),
                    key=lambda t: (-t["weight"], t["name"]),
                )
            ],
            "failed_contract": any(
                t["contract"] and t["status"] in {"failed", "error"} for t in tests
            ),
            "failed_auth_check": any(
                t["status"] in {"failed", "error"}
                and (
                    {"auth", "authentication", "authorization", "authz"} & t["markers"]
                    or auth_terms.search(t["name"].lower())
                )
                for t in tests
            ),
            "failed_p0_or_smoke": any(
                t["status"] in {"failed", "error"}
                and ({"p0", "smoke"} & t["markers"])
                for t in tests
            ),
        }


    def _jtl_observations(self, path: Path) -> dict[str, float]:
        elapsed: list[float] = []
        failures = timeouts = server_errors = 0
        total = 0
        with path.open(encoding="utf-8-sig", newline="") as stream:
            reader = csv.DictReader(stream)
            for row in reader:
                duration = self._number(row.get("elapsed"))
                if duration is None:
                    continue
                total += 1
                elapsed.append(duration)
                success = (row.get("success") or "").strip().lower() == "true"
                code = (row.get("responseCode") or "").strip()
                if not success:
                    failures += 1
                    if "timeout" in (row.get("responseMessage") or "").lower():
                        timeouts += 1
                if code.startswith("5"):
                    server_errors += 1
        if not total:
            raise ValueError(f"{path} contains no valid JMeter samples")
        elapsed.sort()

        return {
            "p95_ms": self._percentile(elapsed, 0.95),
            "p99_ms": self._percentile(elapsed, 0.99),
            "http_5xx_rate": server_errors / total,
            "timeout_rate": timeouts / total,
            "sample_count": float(total),
            "failed_rate": failures / total,
        }


    def _sla_component(
        self,
        sla: dict[str, Any] | None, jtl: Path | None
    ) -> tuple[float | None, dict[str, Any] | None]:
        if sla is None and jtl is None:
            return None, None
        config = sla or {}
        thresholds = config.get("thresholds", {})
        if not isinstance(thresholds, dict):
            raise ValueError("SLA thresholds must be a JSON object")
        observations = config.get("observations", {})
        if not isinstance(observations, dict):
            raise ValueError("SLA observations must be a JSON object")
        observed = dict(observations)
        if jtl is not None:
            observed.update(self._jtl_observations(jtl))
        comparisons: list[bool] = []
        for metric, limit in thresholds.items():
            actual = self._number(observed.get(metric))
            expected = self._number(limit)
            if actual is None or expected is None:
                continue
            comparisons.append(actual <= expected)
        if not comparisons:
            return None, {"observations": observed, "thresholds": thresholds}
        return (
            100.0 * sum(comparisons) / len(comparisons),
            {
                "observations": observed,
                "thresholds": thresholds,
                "checks_passed": sum(comparisons),
                "checks_total": len(comparisons),
            },
        )


    def _security_component(
        self,
        report: dict[str, Any] | None,
    ) -> tuple[float | None, dict[str, Any] | None, bool]:
        if report is None:
            return None, None, False
        if "site" in report:
            findings = []
            risk_levels = {"4": "critical", "3": "high", "2": "medium", "1": "low"}
            for site in report.get("site", []):
                for alert in site.get("alerts", []):
                    severity = risk_levels.get(str(alert.get("riskcode", "")))
                    if severity:
                        findings.append(
                            {"severity": severity, "title": alert.get("name", "ZAP alert")}
                        )
            report = {**report, "findings": findings}
        elif "info" in report and isinstance(report["info"], dict):
            report = {"findings": [report]}
        elif "alerts" in report and "findings" not in report:
            report = {"findings": report["alerts"], "checks": report.get("checks", [])}
        findings = report.get("findings", [])
        checks = report.get("checks", [])
        if not isinstance(findings, list) or not isinstance(checks, list):
            raise ValueError("Security report findings and checks must be JSON arrays")
        penalty = 0
        critical = False
        severity_counts: Counter[str] = Counter()
        for finding in findings:
            if not isinstance(finding, dict):
                raise ValueError("Each security finding must be a JSON object")
            info = finding.get("info", {})
            severity = str(
                finding.get("severity")
                or (info.get("severity") if isinstance(info, dict) else "")
                or ""
            ).lower()
            if severity not in SEVERITY_PENALTIES:
                raise ValueError(f"Unknown security severity: {severity or '(missing)'}")
            severity_counts[severity] += 1
            penalty += SEVERITY_PENALTIES[severity]
            critical |= severity == "critical"
        failed_checks = 0
        auth_failure = False
        for check in checks:
            if not isinstance(check, dict):
                raise ValueError("Each security check must be a JSON object")
            if str(check.get("status", "")).lower() in {"fail", "failed", "error"}:
                failed_checks += 1
                label = " ".join(
                    str(check.get(key, "")) for key in ("name", "category", "type")
                ).lower()
                auth_failure |= "auth" in label or "contract" in label
        penalty += 25 * failed_checks
        return (
            max(0.0, 100.0 - penalty),
            {
                "findings": len(findings),
                "severity_counts": dict(severity_counts),
                "failed_checks": failed_checks,
                "penalty": penalty,
            },
            critical or auth_failure,
        )


    def _grade(self, score: float | None) -> str | None:
        if score is None:
            return None
        for minimum, grade in GRADE_BANDS:
            if score >= minimum:
                return grade
        return "F"


    def _calculate_score(
        self,
        junit_paths: list[Path],
        suite: str | None = None,
        sla_path: Path | None = None,
        jtl_path: Path | None = None,
        security_path: Path | None = None,
        previous_path: Path | None = None,
        environment: str = "unspecified",
        target_label: str = "unspecified",
        run_id: str | None = None,
    ) -> dict[str, Any]:
        junit = self._parse_junit(junit_paths, suite) if junit_paths else None
        sla_value, sla_details = self._sla_component(self._read_json(sla_path), jtl_path)
        security_value, security_details, security_auth_blocker = self._security_component(
            self._read_security(security_path)
        )
        previous = self._read_json(previous_path)
        component_scores: dict[str, float] = {}
        stability_details: dict[str, Any] | None = None
        if junit and junit["total"]:
            if junit["functional_rate"] is not None:
                component_scores["functional"] = 100.0 * junit["functional_rate"]
            if junit["contract_rate"] is not None:
                component_scores["contract"] = 100.0 * junit["contract_rate"]
            total = junit["total"]
            skip_rate = junit["skipped"] / total
            flaky_rate = junit["flaky_count"] / total
            variance = 0.0
            previous_functional = (
                previous.get("component_scores", {}).get("functional")
                if previous
                else None
            )
            current_functional = component_scores.get("functional")
            if current_functional is not None and self._number(previous_functional) is not None:
                variance = statistics.pstdev(
                    [float(previous_functional), current_functional]
                ) / 100.0
            instability = min(1.0, skip_rate + flaky_rate + min(1.0, variance * 2))
            component_scores["stability"] = 100.0 * (1.0 - instability)
            stability_details = {
                "skip_rate": round(skip_rate, 4),
                "flaky_rate": round(flaky_rate, 4),
                "functional_pass_rate_population_stddev": round(variance, 4),
                "combined_instability_penalty": round(instability, 4),
            }
        if sla_value is not None:
            component_scores["sla"] = sla_value
        if security_value is not None:
            component_scores["security"] = security_value

        configured_weights = self.weights
        used_weights = {
            key: weight
            for key, weight in configured_weights.items()
            if key in component_scores
        }
        weight_sum = sum(used_weights.values())
        normalized = (
            {key: weight / weight_sum for key, weight in used_weights.items()}
            if weight_sum
            else {}
        )
        score = (
            sum(component_scores[key] * normalized[key] for key in normalized)
            if normalized
            else None
        )
        caps: list[dict[str, Any]] = []
        if junit and junit["failed_p0_or_smoke"]:
            caps.append({"reason": "failed_p0_or_smoke", "maximum_score": 40})
        if junit and junit["failed_contract"]:
            caps.append({"reason": "failed_contract_check", "maximum_score": 40})
        if junit and junit["failed_auth_check"]:
            caps.append({"reason": "failed_auth_check", "maximum_score": 40})
        if security_auth_blocker:
            caps.append({"reason": "failed_auth_check_or_critical_finding", "maximum_score": 40})
        if score is not None and caps:
            score = min(score, *(cap["maximum_score"] for cap in caps))

        signals_missing = [
            key for key in configured_weights if key not in component_scores
        ]
        failed_names = junit["failed_names"] if junit else []
        previous_score = self._number(previous.get("overall_score")) if previous else None
        return {
            "schema_version": 1,
            "environment": environment,
            "target_label": target_label,
            "run_metadata": {
                "generated_at": datetime.now(timezone.utc).isoformat(),
                "run_id": run_id,
                "suite": suite,
                "junit_files": [str(path) for path in junit_paths],
                "sla_file": str(sla_path) if sla_path else None,
                "jmeter_file": str(jtl_path) if jtl_path else None,
                "security_file": str(security_path) if security_path else None,
            },
            "overall_score": round(score, 2) if score is not None else None,
            "grade": self._grade(score),
            "release_readiness": (
                "RELEASE_BLOCKED"
                if caps
                else "NO_HARD_BLOCKER"
                if score is not None
                else "UNASSESSED"
            ),
            "component_scores": {
                key: round(value, 2) for key, value in component_scores.items()
            },
            "configured_weights": configured_weights,
            "normalized_weights": {key: round(value, 6) for key, value in normalized.items()},
            "signals_used": list(component_scores),
            "signals_missing": signals_missing,
            "caps_applied": caps,
            "test_summary": {
                "total": junit["total"] if junit else 0,
                "passed": junit["passed"] if junit else 0,
                "failed": junit["failed"] if junit else 0,
                "errors": junit["counts"].get("error", 0) if junit else 0,
                "skipped": junit["skipped"] if junit else 0,
                "flaky": junit["flaky_count"] if junit else 0,
                "contract_tests": junit["contract_count"] if junit else 0,
                "status_rates": (
                    {
                        status: round(junit["counts"].get(status, 0) / junit["total"], 4)
                        for status in ("passed", "failed", "error", "skipped")
                    }
                    if junit and junit["total"]
                    else None
                ),
                "top_failing_tests": failed_names[:5],
            },
            "signal_details": {
                "functional": {
                    "risk_weighted_pass_rate": (
                        round(junit["functional_rate"], 4)
                        if junit and junit["functional_rate"] is not None
                        else None
                    )
                },
                "stability": stability_details,
                "contract": {
                    "pass_rate": (
                        round(junit["contract_rate"], 4)
                        if junit and junit["contract_rate"] is not None
                        else None
                    )
                },
                "sla": sla_details,
                "security": security_details,
            },
            "baseline": {
                "previous_score": previous_score,
                "delta": (
                    round(score - previous_score, 2)
                    if score is not None and previous_score is not None
                    else None
                ),
            },
        }


    def _render_markdown(self, result: dict[str, Any]) -> str:
        score = result["overall_score"]
        lines = [
            "# Black-Box Quality Score",
            "",
            f"**Grade:** {result['grade'] or 'N/A'}  ",
            f"**Score:** {score if score is not None else 'N/A'} / 100  ",
            f"**Release readiness:** {result['release_readiness']}",
            f"**Environment / target:** {result['environment']} / {result['target_label']}",
        ]
        delta = result["baseline"]["delta"]
        lines.append(
            f"**Delta vs. previous baseline:** {delta:+.2f}"
            if delta is not None
            else "**Delta vs. previous baseline:** unavailable"
        )
        summary = result["test_summary"]
        lines.extend(
            [
                "",
                f"**Tests:** {summary['passed']} passed, {summary['failed']} failed, "
                f"{summary['errors']} errors, "
                f"{summary['skipped']} skipped, {summary['flaky']} flaky",
                "",
                "| Signal | Score | Configured weight | Normalized weight |",
                "|---|---:|---:|---:|",
            ]
        )
        for signal, component in result["component_scores"].items():
            lines.append(
                f"| {signal} | {component:.2f} | "
                f"{result['configured_weights'][signal]:.0%} | "
                f"{result['normalized_weights'][signal]:.1%} |"
            )
        lines.extend(
            [
                "",
                f"**Signals used:** {', '.join(result['signals_used']) or 'none'}  ",
                f"**Signals missing:** {', '.join(result['signals_missing']) or 'none'}",
                "",
                "**Top failing endpoints/journeys (JUnit test identifiers):**",
            ]
        )
        failures = summary["top_failing_tests"]
        lines.extend([f"- `{name}`" for name in failures] if failures else ["- None recorded"])
        if result["caps_applied"]:
            lines.extend(["", "**Caps applied:**"])
            lines.extend(
                f"- {cap['reason']} (maximum score {cap['maximum_score']})"
                for cap in result["caps_applied"]
            )
        lines.append("")
        return "\n".join(lines)

