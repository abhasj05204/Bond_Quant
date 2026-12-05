# Cash-flow generation

## Contractual schedule

The schedule is generated from immutable BondTerms. A coupon interval is 12 / frequency months. Without explicit coupon dates, the maturity date is the backward anchor, allowing a short first stub. An explicit penultimate coupon anchors the regular grid when supplied; otherwise an explicit first coupon does. If the last explicit date was clipped, the first coupon may provide a consistent alternative anchor. Both explicit dates must lie on the same regular grid. If there are insufficient terms to distinguish clipped nominal roll dates, the selected anchor's day is used. EOM applies when that anchor is a month-end date.

Every grid date is computed from its original anchor. The grid extends far enough to cover issue and maturity, including notional dates. Explicit first and penultimate dates remove intermediate regular boundaries before or after them, allowing long stubs. The issue and maturity dates themselves remain contractual endpoints. At most 12,000 grid intervals are supported; notional dates beyond Python's date range are rejected. Zero-coupon bonds have one redemption period.

ACT/ACT ICMA receives the subset of the notional grid covering each contractual period. Regular periods therefore accrue 1 / frequency, and long or short stubs accrue the appropriate overlapping reference fractions.

## Cash amounts

For each period, compute C = face value × annual coupon rate × contractual year fraction. Redemption is face value × redemption factor, paid only at maturity. No display rounding is applied. Intermediate calculations use the existing 34-digit Decimal context.

Payment dates are adjusted using the term-sheet business-day rule and resolved holiday calendar. Accrual dates stay unadjusted. No extra coupon interest is added merely because the payment was postponed. A payment must be after its accrual start, and adjusted payments may coincide but cannot reverse ordering. The schedule retains individual contractual flows even if payment dates coincide.

## Settlement and entitlement

Settlement must be on or after issue, strictly before contractual maturity, and before the adjusted redemption payment. A payment on settlement belongs to the seller; remaining flows are those with payment dates strictly after settlement. For each unpaid coupon, accrued interest equals the full coupon if its contractual accrual period has ended, the partial contractual coupon if settlement is inside the period, or zero if the period has not started. Thus a delayed coupon can contribute its entire amount in addition to the next period's partial accrual; an already paid early coupon is excluded. Zero-coupon accrued interest is zero.

This is an explicit no-ex-coupon entitlement policy, not a universal market settlement convention. The engine does not model ex-dividend periods, adjusted accrual dates, payment lags, floating coupons or amortization. Calendar existence is checked here, and actual market calendars must be supplied by the caller when needed. Flat-yield discounting and clean/dirty valuation are implemented; see PRICING.md.

## Commands

```sh
make cashflows
PYTHONPATH=src python -m bondquant cashflows --input data/samples/fixed_rate.json
```

Supply one or more custom calendars with repeated `--calendar path/to/calendar.json` flags. The same bounded strict JSON reader is used for requests and calendars. Results include unadjusted accrual dates, adjusted payment date, year fraction, coupon, principal, total, remaining totals and accrued interest; numbers are exact decimal strings under the working precision.

## Verification

The standard-library suite covers all frequencies, long and short stubs, February clipping, custom holidays, delayed payments, settlement boundaries, precision isolation and 150 seeded instruments. QuantLib 1.40 is used independently to compare coupon amounts, dates, redemption and accrued interest for ordinary cases. Monetary reference tolerance is 1e-8 absolute currency units on the tested notional of 10,000; this is not a universal error bound or proof of 34-digit reference accuracy.
