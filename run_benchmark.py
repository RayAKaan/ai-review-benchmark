"""CLI entry point for the AI Review Benchmark.

Commands:
  run      Run reviewers on cases and persist results.
  report   Print coverage table + agreement report from a results file.
  list     List available reviewers and cases.
"""

from __future__ import annotations

import argparse
import sys

from benchmark.runner import run, list_reviewers
from benchmark.cases import all_cases
from benchmark.report import generate_report


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="AI Review Benchmark")
    sub = parser.add_subparsers(dest="command", required=True)

    p_run = sub.add_parser("run", help="Run reviewers on cases")
    p_run.add_argument("--reviewer", action="append", default=[],
                       help="Reviewer name (repeatable). Defaults to all.")
    p_run.add_argument("--cases", nargs="*", default=None,
                       help="Case ids to run. Defaults to all.")
    p_run.add_argument("--out", default="reports/benchmark_run.json",
                       help="Output results JSON path.")
    p_run.add_argument("--no-resume", action="store_true",
                       help="Do not resume; overwrite the output file.")

    p_report = sub.add_parser("report", help="Print coverage + agreement report")
    p_report.add_argument("--in", dest="infile", required=True,
                          help="Results JSON file produced by `run`.")

    sub.add_parser("list", help="List reviewers and cases")

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "list":
        print("Reviewers:", ", ".join(list_reviewers()))
        print("Cases:", ", ".join(c.case_id for c in all_cases()))
        return 0

    if args.command == "run":
        reviewers = args.reviewer or list_reviewers()
        cases = args.cases or [c.case_id for c in all_cases()]
        results = run(
            reviewers=reviewers,
            cases=cases,
            out=args.out,
            resume=not args.no_resume,
        )
        print(f"Ran {len(results)} reviewer-case results -> {args.out}")
        return 0

    if args.command == "report":
        report = generate_report(args.infile)
        print(report["coverage"])
        print(report["scoring"])
        return 0

    parser.print_help()
    return 1


if __name__ == "__main__":
    sys.exit(main())
