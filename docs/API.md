# HTTP API

The stateless FastAPI adapter calls the same financial core as the CLI. Install separately with `python -m pip install -r requirements-api.txt`, then run `make api`. On Windows set PYTHONPATH to src and run `python -m uvicorn bondquant.api:app`. Swagger is at /docs and OpenAPI at /openapi.json. The existing CLI remains dependency-free.

All POST bodies are JSON objects. The request property is an unchanged pricing request from data/samples. Monetary values and rates in responses are exact decimal strings; send decimal strings from browser clients to avoid JavaScript number rounding.

| Path | Required fields | Optional fields |
|---|---|---|
| GET /health | none | none |
| POST /v1/validate | request | none |
| POST /v1/price | request | calendars |
| POST /v1/cashflows | request | calendars |
| POST /v1/yield | request, target_price | calendars, clean (default true) |
| POST /v1/curve | market | dates, spread |
| POST /v1/risk | request | calendars, bump_bps, axis |
| POST /v1/scenarios | request | calendars, shocks, axis |
| POST /v1/demand | dataset | request or price, calendars, changes, extrapolate |
| POST /v1/batch | requests | calendars, workers, include_cashflows |

Example (from repository root):

```sh
python -c 'import json; print(json.dumps({"request": json.load(open("data/samples/fixed_rate.json"))}))' > /tmp/price.json
curl -H 'Content-Type: application/json' --data-binary @/tmp/price.json http://localhost:8000/v1/price
```

Calendars are an array of existing calendar mappings; omitted means weekends-only registry. Shocks are basis points; changes are percentages; target_price is in bond currency, not per 100. Curve dates default to market pillars. Demand uses latest observation price if neither request nor price is supplied.

Errors use {"error":{"code":"...","field":"...","message":"..."}}. Invalid JSON or duplicate keys returns 400, incorrect media type 415, body too large 413, financial validation 422, concurrent batch admission failure 503. Individual batch row errors stay in a 200 response. Unexpected server faults are not disguised as client errors.

HTTP payloads are capped at 2 MiB, calendars at 16, batch rows at 1000 and workers at 4. One batch at a time is admitted per server process. Use the CLI for larger portfolios. These are conservative operational limits, not measured capacity. CPU-bound handlers run in the framework thread pool; parallel batch work uses spawned processes. No authentication, persistence or distributed rate limiting is included; add ingress limits before public exposure. CORS defaults to http://localhost:3000 and can be overridden with comma-separated BONDQUANT_CORS_ORIGINS. CORS is not authentication.

Run `python -m pip install -r requirements-api-test.txt` and `make api-test` for integration tests. `make api-docker` builds and runs a separate non-root API container.
