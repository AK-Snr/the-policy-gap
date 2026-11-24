# Data manifest

Machine-readable authoritative record: `data/metadata/manifest.json` (URL, repository-relative payload path, SHA256, bytes, UTC retrieval timestamp). Per-payload metadata also accompanies each cached source. `download_errors.json` is empty after successful serial retries. Data are private local research inputs, not licensed redistribution artifacts.

| Dataset | Original source | Available / current use | Limits |
|---|---|---|---|
| Headline CPI annual rate D7G7 / MM23 | https://www.ons.gov.uk/economy/inflationandpriceindices/timeseries/d7g7/mm23 | Current JSON + 132 archived release snapshots; conservative as-of forecasts | Earliest archived target not guaranteed first release |
| GDP QoQ CVM SA IHYQ / PN2 | https://www.ons.gov.uk/economy/grossdomesticproductgdp/timeseries/ihyq/pn2 | Current JSON + 47 archived releases | Revisions, short quarterly evaluation sample |
| Daily SONIA OIS fitted curves | https://www.bankofengland.co.uk/statistics/yield-curves | Three historical workbook blocks in ZIP + latest month; source spot curves, CC rates | Latest-vintage history; no executable bid/ask or premia |
| UKMPD | https://www.bankofengland.co.uk/working-paper/2023/measuring-monetary-policy-in-the-uk-ukmpd | 421 announcement/press-conference records; surprises and factors | Source LSEG rights, factor construction and information effects |
| Daily Bank Rate IUDBEDR | https://www.bankofengland.co.uk/boeapps/database/ | Integrated in executable ingestion, official change cross-check and MPC decision mapping | UKMPD source event coverage and simple categorical mapping limitations apply |

ONS source terms: Open Government Licence with source exceptions. BoE and underlying data owners retain relevant rights; check their legal notices before any publication/redistribution. No proprietary access is claimed. Data handling and licence review remain limited to personal local research.

Further feasibility work: labour/wages/services CPI, authentic MPC decision/vote history, tradable instrument returns/costs and historical publication calendars. These are dependencies of the full Tier 1 question, not replaced by synthetic data.

Official rate-change reference: https://www.bankofengland.co.uk/boeapps/database/Bank-Rate.asp . Daily Bank Rate is cross-checked against 72 overlapping change entries.
