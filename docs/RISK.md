# Risk and sensitivity

All sensitivity measures use settlement dirty price P and fixed contractual cash flows. Rates are annual fractions. One basis point is 0.0001. Accrued interest is unchanged by rate shocks.

## Analytical measures

For periodic flat yield y, frequency m, discount horizon t_i and normalized PV weight w_i = PV_i/P:

- Macaulay duration = sum(w_i*t_i).
- Modified duration = Macaulay/(1+y/m).
- Convexity = sum(w_i*t_i*(t_i+1/m))/(1+y/m)^2.
- Analytical DV01 = P*modified_duration*0.0001, a signed loss estimate for a one-bp upward shift.

These formulas differentiate the implemented discount function; they do not imply street-convention equivalence for all adjusted dates. Analytical measures are not reported for curve pricing.

## Numerical measures

For a symmetric bump h (annual fraction), let P_minus and P_plus be repriced dirty values:

- Effective duration = (P_minus-P_plus)/(2*P*h).
- Effective convexity = (P_minus+P_plus-2*P)/(P*h^2).
- Numerical DV01 = P*effective_duration*0.0001.
- PV01 = P - P(y+0.0001), the actual one-bp upward repricing loss, even when the derivative bump differs from one bp.

A positive DV01 or PV01 means a loss on an upward rate shock. Names are local conventions; other systems may use different signs or definitions. Duration is measured in years under the selected discount convention and convexity in squared years. Currency sensitivities are absolute amounts for the input notional, not per 100.

Curve rate shocks shift every zero-rate node in parallel; spread shocks change only the parallel credit spread. Both preserve the original snapshot, calendars, settlement and bond terms. Under the current additive spread model they have equivalent pricing effects when valid. No key-rate duration, default probability, stochastic model, or hedge recommendation is implied.

## Scenarios and bounds

The default shocks are -100, -50, -25, 0, 25, 50 and 100 bp. Up to 201 scenarios are accepted in input order. Absolute shocks are bounded to 10000 bp; invalid shifted rate domains return a per-scenario error rather than a fabricated price. Invalid baseline or shock axis rejects the request. Numerical derivatives require both bump directions to be valid; no silent one-sided fallback. Bump range is 0.001 to 100 bp. Near numerical boundaries, cancellation or invalid rate domains can limit derivative accuracy.

## Run

```sh
make risk
PYTHONPATH=src python -m bondquant risk --input data/samples/fixed_rate_curve.json --axis spread
PYTHONPATH=src python -m bondquant scenarios --input data/samples/fixed_rate.json --shock-bps=-100 --shock-bps=100
```

QuantLib reference comparisons use regular ICMA fixed-rate bonds across four frequencies, two settlements and four yields. Analytical duration and convexity are compared at absolute tolerances 1e-10 and 1e-9 respectively. Finite-difference convergence, zero-coupon closed forms, notional scaling, positive convexity of periodic flat-yield bonds, and context independence are separately tested. This is not a universal accuracy bound.
