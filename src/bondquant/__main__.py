import argparse
import json
from datetime import date
from pathlib import Path

from bondquant import __version__
from bondquant.batch import price_batch
from bondquant.elasticity.data import DemandDataset
from bondquant.elasticity.model import fit_demand
from bondquant.elasticity.arc import arc_elasticity
from bondquant.elasticity.scenarios import price_scenarios, bond_price_scenarios, DEFAULT_CHANGES
from bondquant.precision import decimal_value
from bondquant.risk.numerical import analyze_risk
from bondquant.risk.scenarios import scenarios, DEFAULT_SHOCKS
from bondquant.domain.market import MarketSnapshot
from bondquant.market import ZeroCurve
from bondquant.precision import decimal_text
from bondquant.pricing.engine import price_bond
from bondquant.pricing.yield_solver import solve_yield
from bondquant.cashflows import generate_cashflows
from bondquant.calendars import CalendarRegistry, HolidayCalendar
from bondquant.domain.errors import InputError
from bondquant.domain.io import load_json, load_request, request_summary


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
    pricing = commands.add_parser("price", help="price a bond using a yield or market curve")
    solver = commands.add_parser("yield", help="solve yield from a target price")
    risk = commands.add_parser("risk", help="calculate bond sensitivities")
    stress = commands.add_parser("scenarios", help="reprice under rate shocks")
    risk.add_argument("--bump-bps", default="1")
    stress.add_argument("--shock-bps", action="append")
    for command in (risk, stress):
        command.add_argument("--axis", choices=("rate", "spread"), default="rate")
    for command in (pricing, solver, risk, stress):
        command.add_argument("--input", type=Path, required=True)
        command.add_argument("--calendar", type=Path, action="append", default=[])
    solver.add_argument("--target-price", required=True)
    solver.add_argument("--dirty", action="store_true", help="target is dirty rather than clean price")
    curve = commands.add_parser("curve", help="inspect a market snapshot")
    curve.add_argument("--input", type=Path, required=True)
    curve.add_argument("--date", action="append", default=[])
    curve.add_argument("--spread", default="0")
    demand = commands.add_parser("demand", help="estimate price elasticity and simulate demand")
    demand.add_argument("--input", type=Path, required=True)
    demand.add_argument("--price")
    demand.add_argument("--bond-request", type=Path)
    demand.add_argument("--change-pct", action="append")
    demand.add_argument("--extrapolate", action="store_true")
    demand.add_argument("--calendar", type=Path, action="append", default=[])
    batch = commands.add_parser("batch", help="price a list of independent bond requests")
    batch.add_argument("--input", type=Path, required=True)
    batch.add_argument("--workers", type=int, default=1)
    batch.add_argument("--calendar", type=Path, action="append", default=[])
    batch.add_argument("--include-cashflows", action="store_true")
    args = parser.parse_args()
    try:
        if args.command == "smoke":
            result = smoke(args.input)
        elif args.command == "batch":
            calendars = [HolidayCalendar.from_mapping(load_json(path)) for path in args.calendar]
            result = price_batch(load_json(args.input, max_bytes=128 * 1024 * 1024), workers=args.workers,
                                 calendars=calendars, include_cashflows=args.include_cashflows)
        elif args.command == "demand":
            data = DemandDataset.from_mapping(load_json(args.input))
            model = fit_demand(data)
            if args.price is not None and args.bond_request is not None:
                raise InputError("price", "provide price or bond request, not both")
            changes = args.change_pct or DEFAULT_CHANGES
            if args.bond_request is not None:
                registry = CalendarRegistry([HolidayCalendar.from_mapping(load_json(path)) for path in args.calendar])
                result = bond_price_scenarios(model, price_bond(load_request(args.bond_request), registry),
                                              changes, extrapolate=args.extrapolate)
            else:
                price = decimal_value(args.price, "price") if args.price is not None else data.observations[-1].price
                result = price_scenarios(model, price, changes, extrapolate=args.extrapolate)
            a, b = data.observations[0], data.observations[-1]
            result["endpoint_arc_elasticity"] = (decimal_text(arc_elasticity(a.price, a.quantity, b.price, b.quantity))
                                                  if a.price != b.price else None)
        elif args.command == "curve":
            snapshot = MarketSnapshot.from_mapping(load_json(args.input))
            curve = ZeroCurve(snapshot, snapshot.extrapolation, args.spread)
            days = args.date or [p.maturity_date.isoformat() for p in snapshot.points]
            result = {"snapshot_id": snapshot.snapshot_id, "source": snapshot.source,
                      "as_of_date": snapshot.as_of_date.isoformat(), "currency": snapshot.currency,
                      "points": [{"date": day, "zero_rate": decimal_text(curve.zero_rate(day)),
                                  "discount_factor": decimal_text(curve.discount(day))} for day in days]}
        elif args.command == "validate":
            result = request_summary(load_request(args.input))
        else:
            request = load_request(args.input)
            calendars = []
            for path in args.calendar:
                calendars.append(HolidayCalendar.from_mapping(load_json(path)))
            registry = CalendarRegistry(calendars)
            if args.command == "price":
                result = price_bond(request, registry).as_dict()
            elif args.command == "risk":
                result = analyze_risk(request, args.bump_bps, axis=args.axis, calendars=registry)
            elif args.command == "scenarios":
                result = scenarios(request, args.shock_bps or DEFAULT_SHOCKS, axis=args.axis, calendars=registry)
            elif args.command == "yield":
                result = solve_yield(request, args.target_price, clean=not args.dirty, calendars=registry).as_dict()
            else:
                result = generate_cashflows(request.bond, registry).as_dict(request.settlement_date)
    except InputError as exc:
        parser.exit(2, json.dumps({"error": exc.as_dict()}, sort_keys=True) + "\n")
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.exit(2, f"Invalid sample: {exc}\n")
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
