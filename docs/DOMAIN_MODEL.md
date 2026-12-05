# Financial domain contract

## Units and supported instruments

The initial domain is a fixed-rate bullet bond or a zero-coupon bullet bond. Rates are annual decimal fractions: 8% is 0.08, not 8. Face value, accrued interest and quoted amounts are absolute amounts in the bond currency. A redemption factor of 1 means repayment of 100% of face value. A positive fixed coupon and a nonzero frequency are required; a zero-coupon bond uses zero rate and frequency none. There is no embedded option, amortizing principal or floating reset in this version.

BondTerms records contractual issue and maturity dates, currency, coupon and redemption terms, frequency, day-count convention, business-day rule, holiday calendar ID, EOM rule and optional first/penultimate coupon dates. The latter are unadjusted contractual dates; their feasibility and the resulting schedule are checked in the schedule engine. An identifier's syntax is validated, but currency membership is not verified against an external currency list. The calendar registry resolves holiday calendar identifiers; schedule generation uses it rather than structural term-sheet validation. No currency conversion is performed.

## Valuation input

PricingRequest requires explicit valuation and settlement dates, with issue <= valuation <= settlement < maturity. Pre-issue and matured valuations are outside the initial scope. It accepts exactly one of a flat nominal annual yield or a market snapshot. Yield compounding is periodic, defaulting to coupon frequency (annual for a zero-coupon bond); callers can override it.

MarketSnapshot is immutable and contains an explicit as-of date, currency, source label, curve day-count and rate convention, and sorted dated annual zero-rate nodes. It is not a par-yield curve. Compounding may be periodic, simple or continuous. A curve uses its own day count, not the bond coupon convention. ACT/ACT ICMA is excluded from curves and zero-coupon terms because no reference coupon schedule is available. The snapshot date must not follow the valuation date; older snapshots are permitted and should be reported. Bond and curve currencies must match. A signed credit spread is allowed only with curve valuation. Periodic rates and spread-adjusted curve nodes require a positive discount base. The curve engine checks simple-compounding discount domains, interpolates zero rates, applies explicit extrapolation and normalizes discount factors to settlement.

## Precision policy

- Arithmetic uses a fresh local Decimal context: 34 significant digits, ROUND_HALF_EVEN, exponent range -999 to 999, explicit traps for invalid operations, division by zero and overflow.
- Input decimals accept strings, integers or Decimal values. JSON fractional tokens are decoded directly into Decimal. Python floats, booleans, NaN and infinity are rejected. Input precision is capped at 34 digits, stored exponent -34 to 24 and nonzero adjusted exponent -18 to 24. Rates are bounded to annual fractions between -10 and 10; fixed coupon rates must be positive. These are engineering scope limits, not market standards.
- Monetary rounding is an output-boundary operation with 0–8 decimal places. Intermediate values must not be rounded to display precision. Unrepresentable rounded results produce an explicit error. Serialized decimals are canonical strings, never binary floats.
- PriceAmounts stores dirty price and nonnegative accrued interest for the supported live, non-ex-coupon bonds. Clean price is derived as dirty minus accrued at working precision; no independent display rounding policy is promised yet. This model does not itself calculate a price.

## Boundary checks

Models are frozen and validate on construction, including direct Python calls. Unknown or missing fields, invalid dates, impossible date ordering, incompatible instrument conventions, duplicate JSON keys, nonfinite tokens, and invalid rate domains are rejected explicitly. Single-request files are limited to 2 MiB, 32 JSON nesting levels and 10,000 curve points to bound work. Structured validation errors carry a code, field and message. These are initial single-request limits, not batch limits.

## Try it

Run `make validate` from the repository root. The three sample files describe a regular fixed-rate bond with a flat yield, a zero-coupon bond with a synthetic curve, and an irregular fixed-rate term sheet. They are illustrative, not live financial data. The command returns a deterministic validation summary only. Date conventions, contractual schedules, cash flows and accrued interest are implemented. Use `make cashflows` to inspect payment amounts. Flat-yield discounting and valuation are implemented. Curve interpolation and curve valuation are implemented.

Tests cover accepted and rejected terms, exact fractional tokens, repeated and parallel decimal operations, independent caller/default contexts, output serialization and hostile JSON inputs.
