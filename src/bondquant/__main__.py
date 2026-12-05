import argparse
import json
from datetime import date
from pathlib import Path

from bondquant import __version__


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
    args = parser.parse_args()
    try:
        result = smoke(args.input)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.exit(2, f"Invalid sample: {exc}\n")
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
