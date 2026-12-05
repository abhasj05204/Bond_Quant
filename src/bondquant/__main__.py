import argparse
import json
from datetime import date
from pathlib import Path

from bondquant import __version__
from bondquant.cashflows import generate_cashflows
from bondquant.calendars import CalendarRegistry, HolidayCalendar
from bondquant.domain.errors import InputError
from bondquant.domain.io import load_request, request_summary


def smoke(path: Path) -> dict[str, str]:
    with path.open(encoding="utf-8") as source:
        data = json.load(source)
    if not isinstance(data, dict):
        raise ValueError("sample must be a JSON object")
    if data.get("schema_version") != 1 or type(data["schema_version"]) is not int:
        raise ValueError("unsupported sample schema version")
    if data.get("source") != "synthetic":
        raise ValueError("foundation sample must be marked synthetic")
    raw_date = data["valuation_date"]
    valuation_date = date.fromisoformat(raw_date)
    if valuation_date.isoformat() != raw_date:
        raise ValueError("valuation_date must use YYYY-MM-DD")
    return {
        "engine": "bondquant",
        "version": __version__,
        "valuation_date": valuation_date.isoformat(),
        "status": "foundation-ready",
        "source": "synthetic",
    }


def main() -> int:
    parser = argparse.ArgumentParser(prog="bondquant")
    commands = parser.add_subparsers(dest="command", required=True)
    check = commands.add_parser("smoke", help="validate a foundation sample")
    check.add_argument("--input", type=Path, required=True)
    validate = commands.add_parser("validate", help="validate financial terms without pricing")
    validate.add_argument("--input", type=Path, required=True)
    cashflows = commands.add_parser("cashflows", help="generate remaining contractual payments")
    cashflows.add_argument("--input", type=Path, required=True)
    cashflows.add_argument("--calendar", type=Path, action="append", default=[])
    args = parser.parse_args()
    try:
        if args.command == "smoke":
            result = smoke(args.input)
        elif args.command == "validate":
            result = request_summary(load_request(args.input))
        else:
            request = load_request(args.input)
            calendars = []
            for path in args.calendar:
                with path.open(encoding="utf-8") as source:
                    calendars.append(HolidayCalendar.from_mapping(json.load(source)))
            result = generate_cashflows(request.bond, CalendarRegistry(calendars)).as_dict(request.settlement_date)
    except InputError as exc:
        parser.exit(2, json.dumps({"error": exc.as_dict()}, sort_keys=True) + "\n")
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.exit(2, f"Invalid sample: {exc}\n")
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
