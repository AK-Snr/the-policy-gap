# UK-US Public-Data Addendum

## Status

This addendum documents the public-data US research pilot. It does not convert
the pilot into executable rates strategy or human-validated institutional research.

## Implemented

- FRED: headline CPI, core PCE, PCE, real GDP, unemployment, payroll employment,
  effective fed funds, and 2- and 10-year Treasury yields.
- NY Fed: latest SOFR, OBFR and EFFR observation payload.
- Traceable source manifests and SHA-256 integrity checks.
- Transparent classical-Taylor recommendation under explicit assumptions.
- UK-minus-US expected-policy, market-pricing and consensus gap functions.
- Consistent continuously-compounded zero-to-forward curve utilities.
- Reusable fixed-coupon bond pricing and DV01 facade.

## Object distinctions

Effective fed funds and NY Fed overnight rates are historical or latest
overnight observations. They are not Federal Reserve policy endpoints. Treasury
yields are cash-bond yields and are not SOFR OIS forward curves. The platform
does not infer market-implied policy trajectories from these objects.

## Limitations

- No authenticated contemporaneous FRED or NY Fed point-in-time database.
- No executable or historical SOFR futures, Fed-funds futures or OIS archive.
- No Treasury repo, collateral, bid/ask or execution-cost data.
- No independently estimated Fed reaction function or neutral-real-rate model.
- No US backtest.
- No claim of forecast skill or a tradable UK-US divergence.

The result is a reusable public-data foundation and transparent sensitivity
framework, not institutional execution approval.
