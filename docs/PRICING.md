# Flat-yield valuation

All amounts are absolute bond currency units. Rates are annual decimal fractions, not percentages. The pricing date is settlement, not the earlier valuation date. Only future entitled payments from the cash-flow engine are discounted.

## Discount factors

For periodic compounding with frequency m, DF(t) = (1 + y/m)^(-m*t). The base must be positive. The shared primitive also supports simple DF(t) = 1/(1+y*t) and continuous DF(t) = exp(-y*t), also used by the market curve engine. The public flat-yield request uses periodic compounding only.

Dirty price = sum(CF_i * DF_i). Clean price = dirty price - accrued interest. Quotes per 100 are absolute price divided by face value times 100. No display rounding is performed. Every discounted payment includes its date, horizon, factor and present value. A zero yield gives the undiscounted sum; negative yields are supported within the rate and numerical domains.

## Discount time

For non-ICMA conventions use the bond's day-count fraction from settlement to actual payment. For ACT/ACT ICMA, accumulate contractual reference-period fractions from settlement to the contractual coupon end. Adjust payment delays or advances using ACT/365F outside the active contractual period; a preceding payment within the active period uses its own ICMA reference fraction. A delayed payment whose accrual has ended uses ACT/365F from settlement. A nonpositive adjusted ICMA horizon is explicitly rejected. This is a declared timing policy, not a claim of universal street-yield convention parity. A non-ICMA synthetic day count can produce a zero horizon for distinct dates.

## Yield inversion

Given an absolute clean price, add accrued interest to obtain the target dirty price; dirty inputs can be supplied directly. With nonnegative future payments and at least one positive discount horizon, dirty price decreases with yield. Bisection reuses the timed cash flows, brackets rates between max(-10, -m + 1e-30) and 10, and stops on a relative price residual of 1e-25 plus rate bracket width 1e-27, or exact working-precision equality. Endpoint solutions are also checked. The iteration cap is 160. Unbracketed prices, non-identifiable yields, unsupported timing and nonconvergence are explicit errors. These tolerances are internal targets, not market accuracy guarantees; extreme cases may fail rather than silently return an inaccurate number.

Arithmetic uses the scoped 34-significant-digit Decimal context. Decimal powers and exponential functions are rounded; 34-digit working precision is not a proof of 34-digit final accuracy. Overflow or underflow of a positive discount factor or present value produces an explicit numerical-range error. QuantLib is test-only, with an absolute 1e-8 monetary tolerance on the tested 10,000 notional for regular ICMA bonds and zero-coupon ACT/365F bonds. The suite also exercises negative yields, clean/dirty identity, price monotonicity, notional scaling, large-price round trips and deterministic concurrency.

## Commands

```sh
make run
PYTHONPATH=src python -m bondquant price --input data/samples/fixed_rate.json
PYTHONPATH=src python -m bondquant yield --input data/samples/fixed_rate.json --target-price 9500
```

The target is clean by default; add --dirty for dirty price. All sample inputs are synthetic. MarketSnapshot pricing is now available; see MARKET_CURVES.md. The yield solver still accepts flat-yield requests only.
