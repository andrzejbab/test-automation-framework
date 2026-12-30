#!/usr/bin/env python3
"""Command-line interface for the black-box quality score."""

from __future__ import annotations

import argparse
import csv
import json
import os
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

from .quality_score import QualityScore


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--junit", action="append", type=Path, default=[])
    parser.add_argument("--suite", choices=("smoke", "contract", "regression"))
    parser.add_argument("--sla", type=Path)
    parser.add_argument("--jmeter-jtl", type=Path)
    parser.add_argument("--security", type=Path)
    parser.add_argument("--previous", type=Path)
    parser.add_argument("--environment", default="unspecified")
    parser.add_argument("--target-label", default="unspecified")
    parser.add_argument("--run-id", default=os.getenv("GITHUB_RUN_ID"))
    parser.add_argument("--output-dir", type=Path, default=Path("artifacts"))
    args = parser.parse_args(argv)
    if "://" in args.target_label:
        parser.error("--target-label must be a non-sensitive label, not a URL")
    for path in [*args.junit, args.sla, args.jmeter_jtl, args.security, args.previous]:
        if path is not None and not path.is_file():
            parser.error(f"input artifact does not exist: {path}")
    try:
        scorer = QualityScore()
        result = scorer.calculate(
            junit_paths=args.junit,
            suite=args.suite,
            sla_path=args.sla,
            jtl_path=args.jmeter_jtl,
            security_path=args.security,
            previous_path=args.previous,
            environment=args.environment,
            target_label=args.target_label,
            run_id=args.run_id,
        )
    except (ET.ParseError, csv.Error, OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"quality-score: {exc}", file=sys.stderr)
        return 2
    json_path, markdown_path = scorer.write_reports(result, args.output_dir)
    print(f"Wrote {json_path}")
    print(f"Wrote {markdown_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
