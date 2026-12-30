import json

from utility.quality_score import QualityScore
from utility.quality_score.main import main


def junit_case(name, markers, result="passed", flaky=False):
    detail = {
        "passed": "",
        "failed": "<failure message='assertion failed'/>",
        "error": "<error message='test error'/>",
        "skipped": "<skipped message='not run'/>",
    }[result]
    if flaky:
        detail += "<flakyFailure message='passed on retry'/>"
    return (
        f"<testcase classname='tests.api' name='{name}' time='0.2'>"
        f"<properties><property name='markers' value='{markers}'/></properties>"
        f"{detail}</testcase>"
    )


def write_junit(tmp_path, *cases):
    path = tmp_path / "junit.xml"
    path.write_text(
        "<testsuites><testsuite>" + "".join(cases) + "</testsuite></testsuites>",
        encoding="utf-8",
    )
    return path


def test_functional_rate_is_risk_weighted_from_junit_markers(tmp_path):
    path = write_junit(
        tmp_path,
        junit_case("critical", "smoke", "failed"),
        junit_case("ordinary", "regression"),
    )

    result = QualityScore().calculate([path])

    assert result["signal_details"]["functional"]["risk_weighted_pass_rate"] == 0.2
    assert "failed_p0_or_smoke" in {cap["reason"] for cap in result["caps_applied"]}


def test_missing_optional_categories_renormalize_weights(tmp_path):
    path = write_junit(tmp_path, junit_case("ordinary", "regression"))

    result = QualityScore().calculate([path])

    assert result["normalized_weights"] == {"functional": 0.7, "stability": 0.3}
    assert result["signals_missing"] == ["contract", "sla", "security"]
    assert "security" not in result["signals_used"]


def test_skips_and_flaky_retries_reduce_stability(tmp_path):
    path = write_junit(
        tmp_path,
        junit_case("ok", "regression"),
        junit_case("skip", "regression", "skipped"),
        junit_case("retried", "regression", flaky=True),
    )

    result = QualityScore().calculate([path])

    assert result["test_summary"]["skipped"] == 1
    assert result["test_summary"]["flaky"] == 1
    assert result["component_scores"]["stability"] == 33.33
    assert result["signal_details"]["stability"]["skip_rate"] == 0.3333
    assert result["signal_details"]["stability"]["flaky_rate"] == 0.3333


def test_p0_or_smoke_failure_caps_score_and_blocks_release(tmp_path):
    path = write_junit(tmp_path, junit_case("login", "smoke", "failed"))

    result = QualityScore().calculate([path])

    assert result["overall_score"] <= 40
    assert result["release_readiness"] == "RELEASE_BLOCKED"
    assert "failed_p0_or_smoke" in {cap["reason"] for cap in result["caps_applied"]}


def test_contract_failure_caps_score(tmp_path):
    path = write_junit(tmp_path, junit_case("schema", "contract", "failed"))

    result = QualityScore().calculate([path])

    assert result["overall_score"] <= 40
    assert result["release_readiness"] == "RELEASE_BLOCKED"


def test_junit_error_is_reported_separately_from_failure(tmp_path):
    path = write_junit(tmp_path, junit_case("collection", "regression", "error"))

    result = QualityScore().calculate([path])

    assert result["test_summary"]["errors"] == 1
    assert result["test_summary"]["status_rates"]["error"] == 1.0
    assert result["test_summary"]["status_rates"]["failed"] == 0.0


def test_security_json_marks_critical_finding_as_blocker(tmp_path):
    junit = write_junit(tmp_path, junit_case("ok", "regression"))
    security = tmp_path / "security.json"
    security.write_text(json.dumps({"findings": [{"severity": "critical"}]}))

    result = QualityScore().calculate([junit], security_path=security)

    assert result["overall_score"] <= 40
    assert result["release_readiness"] == "RELEASE_BLOCKED"


def test_authentication_failure_caps_score(tmp_path):
    path = write_junit(tmp_path, junit_case("user_login", "functional", "failed"))

    result = QualityScore().calculate([path])

    assert result["overall_score"] <= 40
    assert "failed_auth_check" in {cap["reason"] for cap in result["caps_applied"]}


def test_zap_and_nuclei_severity_formats_are_supported(tmp_path):
    junit = write_junit(tmp_path, junit_case("ok", "regression"))
    zap = tmp_path / "zap.json"
    zap.write_text(json.dumps({"site": [{"alerts": [{"riskcode": "4", "name": "Issue"}]}]}))

    zap_result = QualityScore().calculate([junit], security_path=zap)

    assert "failed_auth_check_or_critical_finding" in {
        cap["reason"] for cap in zap_result["caps_applied"]
    }

    nuclei = tmp_path / "nuclei.jsonl"
    nuclei.write_text(
        '{"template-id":"issue","info":{"severity":"high"}}\n'
        '{"template-id":"second","info":{"severity":"medium"}}\n'
    )

    nuclei_result = QualityScore().calculate([junit], security_path=nuclei)

    assert nuclei_result["signal_details"]["security"]["findings"] == 2


def test_jmeter_observations_are_compared_only_to_explicit_sla(tmp_path):
    jtl = tmp_path / "kpi.jtl"
    jtl.write_text(
        "timeStamp,elapsed,label,responseCode,responseMessage,success\n"
        "1,100,journey,200,,true\n"
        "2,500,journey,503,server error,false\n",
        encoding="utf-8",
    )
    sla = tmp_path / "sla.json"
    sla.write_text(
        json.dumps(
            {
                "thresholds": {
                    "p95_ms": 500,
                    "http_5xx_rate": 0,
                    "timeout_rate": 0,
                }
            }
        ),
        encoding="utf-8",
    )

    result = QualityScore().calculate([], sla_path=sla, jtl_path=jtl)

    assert result["signal_details"]["sla"]["observations"]["p95_ms"] == 500
    assert result["component_scores"]["sla"] == 66.67


def test_cli_writes_json_and_markdown_artifacts(tmp_path):
    path = write_junit(tmp_path, junit_case("ok", "smoke"))
    output = tmp_path / "artifacts"

    assert main(
        [
            "--junit",
            str(path),
            "--suite",
            "smoke",
            "--environment",
            "CI",
            "--target-label",
            "test target",
            "--output-dir",
            str(output),
        ]
    ) == 0

    report = json.loads((output / "quality-score.json").read_text(encoding="utf-8"))
    assert report["schema_version"] == 1
    assert report["test_summary"]["passed"] == 1
    assert "**Release readiness:** NO_HARD_BLOCKER" in (
        output / "quality-score.md"
    ).read_text(encoding="utf-8")


def test_custom_weights_are_kept_on_scorer_instance(tmp_path):
    junit = write_junit(tmp_path, junit_case("ok", "regression"))
    weights = {
        "functional": 0.6,
        "contract": 0.1,
        "sla": 0.1,
        "stability": 0.1,
        "security": 0.1,
    }
    scorer = QualityScore(weights=weights)

    result = scorer.calculate([junit])

    assert result["configured_weights"] == weights
    assert result["normalized_weights"] == {"functional": 0.857143, "stability": 0.142857}
