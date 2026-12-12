import argparse
import json
import os
from datetime import date, datetime, timezone
from pathlib import Path

from backend.app.analytics import generate_experiment_report


def _iso_date(value: str) -> date:
    try:
        return date.fromisoformat(value)
    except ValueError as error:
        raise argparse.ArgumentTypeError(
            "Use an ISO date in YYYY-MM-DD format."
        ) from error


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Report user-level metrics for the script layout A/B test."
    )
    parser.add_argument(
        "--start-date",
        required=True,
        type=_iso_date,
        help="Inclusive UTC start date (YYYY-MM-DD).",
    )
    parser.add_argument(
        "--end-date",
        type=_iso_date,
        default=datetime.now(timezone.utc).date(),  # noqa: UP017
        help="Inclusive UTC end date; defaults to today.",
    )
    parser.add_argument(
        "--database-path",
        type=Path,
        default=Path(os.getenv("DATABASE_PATH", "data/clipforge.db")),
        help="SQLite path; ignored when DATABASE_URL is configured.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="Optional JSON report path; otherwise print to stdout.",
    )
    args = parser.parse_args()

    report = generate_experiment_report(
        args.database_path,
        args.start_date,
        args.end_date,
    )
    output = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    if args.output is None:
        print(output, end="")
    else:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(output, encoding="utf-8")
        print(f"Saved experiment report to {args.output}")


if __name__ == "__main__":
    main()
