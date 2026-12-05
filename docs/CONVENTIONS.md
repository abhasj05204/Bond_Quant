# Financial date conventions

The date layer is independent of bond pricing and HTTP. Call `year_fraction(start, end, convention, reference=None)` with contractual accrual dates; payment-date adjustments are a separate operation. Intervals include the start and exclude the end. Reverse intervals are rejected rather than silently swapped.

## Day counts

| Convention | Calculation |
| --- | --- |
| ACT/360 | Actual elapsed days / 360 |
| ACT/365F | Actual elapsed days / 365, even in leap years |
| ACT/ACT ISDA | Sum of calendar-year portions divided by 365 or 366 |
| ACT/ACT ICMA | Sum of actual days overlapping each notional period / (period length × frequency) |
| 30/360 US | US endpoint adjustments for February month-end and day 31, then synthetic 360-day year |
| 30E/360 | Clip each endpoint day to 30, then synthetic 360-day year |

For the US rule, a starting February month-end becomes day 30; the ending February month-end also becomes 30 when both original dates are February month-ends. An ending day 31 is clipped if the adjusted starting day is 30. This is the QuantLib USA variant, not Bond Basis or the ISDA European variant. These variants are not interchangeable. Do not assume additivity for US 30/360 across arbitrary split dates.

The ISDA calculation combines partial endpoint years and counts intervening full years in constant time. ICMA requires a ReferenceSchedule of increasing regular/notional coupon boundaries covering the accrual interval; no frequency inference from irregular payment dates. Adjacent boundaries must match the frequency, and all boundaries must be consistent with a single nominal roll day, accounting for clipped month-ends. The schedule generator constructs boundaries from a consistent contractual anchor and EOM rule; see CASHFLOWS.md. A binary search locates the first overlapping interval. Rational intermediates are converted to Decimal only once under the 34-digit context.

## Calendars

WEEKENDS means Saturday and Sunday only, not a national market calendar. Custom immutable calendars accept a version-specific identifier, explicit holidays, configurable weekend weekdays (Monday=0), and inclusive coverage dates. Unknown calendar IDs or out-of-coverage business-day queries raise structured errors. The sample file in data/calendars is synthetic and not a complete Indian market holiday list. No live holiday provider is required.

Following rolls forward; Preceding rolls backward. Modified Following tries forward in the original month, otherwise rolls backward. Modified Preceding reverses the directions. Unadjusted leaves the date unchanged without requiring a holiday lookup. A search is limited to 366 days and calendar range boundaries; a wholly closed month can force the opposite-direction fallback into an adjacent month. Calendar coverage must support the searched dates.

Month arithmetic uses an original anchor plus an integer month offset. It clips unavailable days to month-end and preserves month-end when EOM is enabled and the anchor is at month-end. Repeated shifts from a clipped result can drift; generate schedules from the original anchor.

## Verification

Run `make test` for standard-library tests. The independent reference suite uses QuantLib 1.40, a test-only package:

```sh
python -m pip install --no-deps -r requirements-reference.txt
PYTHONPATH=src python -m unittest discover -s tests/reference -v
```

The reference workflow explicitly requires the package, preventing optional skips from being mistaken for parity. It compares five date-count rules on seeded pairs, ICMA on a fixed reference period and a long stub, and all business-day adjustments against a weekend calendar. Float-based reference comparisons use 2e-14 absolute tolerance, not a claim of 34-digit reference accuracy. Exact rational hand-calculated cases, irregular ICMA stubs, calendar edge cases and additivity checks supplement this suite.

References: https://strata.opengamma.io/day_counts/ and https://github.com/lballabio/QuantLib/blob/master/ql/time/daycounters/thirty360.hpp .
