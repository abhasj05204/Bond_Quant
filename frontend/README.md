# BondQuant pricing workstation

Use Node 22.16.0. Start the Python API from the repository root with `make api` after installing requirements-api.txt. In this directory:

```sh
npm ci
npm run dev
```

Open http://localhost:3000. The browser uses NEXT_PUBLIC_API_URL (default http://localhost:8000); copy .env.example to .env.local to override it. The API CORS allowlist must include the frontend origin. Production builds embed the public URL at build time.

The workstation supports fixed-rate and zero-coupon bonds, irregular coupon conventions, yield valuation and a fixed synthetic INR curve. Results come exclusively from the API. Decimal strings are preserved in inputs and exports; summary previews truncate to four fractional digits and show an ellipsis. Changes invalidate previous results, and obsolete requests are cancelled. The schedule shows remaining discounted payments and exact amounts. JSON and CSV downloads are generated locally.

Use `npm run build` then `npm run typecheck` to verify the build. Phase 12 adds the remaining analytics pages and custom market curve editing. No live market feed or public deployment is implied.
