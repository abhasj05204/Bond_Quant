# Market snapshots and zero curves

MarketSnapshot represents dated, single-currency zero rates with an explicit as-of date, day-count convention, compounding convention and source label. The JSON reader is bounded and rejects duplicate keys. Nodes must be ordered by date and produce strictly increasing positive day-count tenors. Curve construction validates discount factors at every node. The same domain model is used for standalone inspection and valuation.

## Interpolation

Compute t(d) as the curve day-count fraction from the snapshot date to date d. Between nodes, z(t) = z_left + (z_right - z_left) * (t - t_left) / (t_right - t_left). Binary search locates adjacent nodes. Before the first node, hold the first zero rate constant; at the snapshot date the discount is one. Beyond the final node, reject by default; opt in to flat_zero to hold the last zero rate constant. The policy is part of the snapshot JSON. Negative rates and single-node curves are supported. A query before the snapshot is rejected. Simple-compounding denominators and periodic bases must remain positive at evaluated dates.

## Pricing

A signed credit spread is added to interpolated zero rates before discounting using the snapshot's compounding convention. This is a parallel zero-rate spread, not a forward-rate or hazard-rate model. Let D(d) be the discount factor from snapshot to date d, including spread. Settlement price is the sum of each entitled cash flow multiplied by D(payment)/D(settlement). This ratio is necessary when settlement differs from the snapshot date. Accrued interest is calculated from contractual bond conventions, not curve day count. Output discount_time is the difference of snapshot tenors; for a nonflat curve the normalized factor cannot generally be recovered from that time and a single yield.

No requirement that discounts decrease is imposed: negative rates or unusual supplied curves may produce increasing discounts. Node validity does not certify absence of arbitrage across all maturities; invalid evaluated discount domains raise errors. Stale snapshots are allowed if dated no later than valuation and the output identifies their date and source. No live market feed, par-yield bootstrapping, FX conversion, or credit default model is implied.

## Usage

```sh
make curve
make run
PYTHONPATH=src python -m bondquant curve --input data/market/synthetic_inr.json --date 2028-03-01
PYTHONPATH=src python -m bondquant price --input data/samples/fixed_rate_curve.json
```

All sample rates are synthetic. Curve construction is O(n); a query uses O(log n) node lookup. Pricing reuses the settlement denominator. Production arithmetic remains Decimal with 34 significant digits. Independent QuantLib tests compare continuous linear zero curves and settlement-normalized bond values; this is double-precision reference parity, not a guarantee of 34-digit accuracy.
