# Price elasticity of demand

The demand engine accepts dated observations of price per 100 face value and positive requested quantity for a single bond and currency. All quantities must use a consistent unit (e.g. number of bonds). Quantity should represent demand rather than executed trade volume unless the limitations of that proxy are understood. The dataset explicitly identifies clean or dirty price basis and synthetic or provided source. Dates must increase strictly; 3 to 10,000 observations and price variation are required. No live observations are bundled.

## Estimation

Arc elasticity is ((Q2-Q1)/(Q2+Q1))/((P2-P1)/(P2+P1)); midpoint factors cancel. Positive prices and nonnegative quantities with positive sum are required, and prices must differ. A single zero-quantity endpoint is valid for arc elasticity but not for log regression.

The point elasticity model is ln(Q) = alpha + beta*ln(P). Centered ordinary least squares estimates beta = Sxy/Sxx. The fitted slope is the constant model elasticity, not a causal estimate. Sxx at or below 1e-40 is rejected to avoid a numerically unidentifiable fit. Positive slopes are retained rather than forcibly made negative. Diagnostics include in-sample log-space R-squared, log residual RMSE, conventional OLS slope standard error and sample count. Constant quantity gives zero slope and undefined R-squared. Standard error assumes independent homoskedastic errors; it is not a robust confidence interval. All arithmetic uses the isolated 34-significant-digit Decimal context.

Predictions exponentiate the fitted conditional log quantity; they are fitted geometric quantities, not bias-corrected arithmetic expectations. Extrapolation beyond the observed price range is rejected by default; opt-in results are explicitly marked. Scenario percentages are bounded to greater than -100 and at most 1000, with up to 201 scenarios. Invalid scenario domains return structured errors. No integer rounding is applied to demand estimates.

## Bond integration

Use the computed clean or dirty price divided by face value times 100, matching the dataset basis. Instrument and currency must match, and observations must not postdate the valuation date. This is a separate demand estimate; it does not feed back into discounted cash-flow fair value. The model assumes other demand drivers are held fixed and does not establish a causal effect from observational data. No liquidity calibration, demand clearing, or trading advice is implied.

## Execution

```sh
make demand
make run
PYTHONPATH=src python -m bondquant demand --input data/samples/demand.json --price 100
PYTHONPATH=src python -m bondquant demand --input data/samples/demand.json --bond-request data/samples/fixed_rate.json
```

The sample contains ten manually constructed synthetic observations, not actual market trades. The CLI additionally reports the first-to-last midpoint arc elasticity when endpoint prices differ. The tests compare the Decimal regression slope against Python's independent statistics.linear_regression implementation in 30 seeded datasets, verify exact inverse demand within numerical tolerance, reject invalid observations and check unit scaling and scenario direction. In-sample fit is not a held-out accuracy metric.
