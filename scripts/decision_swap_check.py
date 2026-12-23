"""After the test: does the decision model still add anything to better prices?

Australia is the one unseen bank with free overnight swap rates, until December
2022. This swaps them in for bank bills and scores the same decisions again. It
also scores the two banks whose market rates are cleanest. It decides nothing.
"""

import pandas as pd

from policy_gap import decision_data as dd
from policy_gap import decision_forecast as df

SPAN = (df.TEST[0], pd.Timestamp("2022-12-31"))


def swap_rates(rates):
    old = pd.read_excel(dd.RAW / "rba_f1dhist.xls", sheet_name="Data", header=None)
    old = old[old[0].map(lambda d: hasattr(d, "year"))]
    new = pd.read_csv(
        dd.RAW / "rba_f1.csv", skiprows=1, encoding="utf-8-sig", low_memory=False
    )
    new = new[new.Title.astype(str).str.match(r"\d\d-[A-Z][a-z]{2}-\d{4}$")]
    table = rates["AU"].copy()
    for name, title, column in (("one", "1-month OIS", 7), ("three", "3-month OIS", 8)):
        late = dd._clean(new[title], new.Title, "%d-%b-%Y")
        early = dd._clean(old[column], old[0])
        joined = pd.concat([early[early.index < late.index[0]], late])
        table[name] = joined.reindex(table.index)
    return rates | {"AU": table}


def line(rows, prices, group):
    rows = rows.reset_index(drop=True)
    gain = df.outcome_losses(rows, "market") - df.outcome_losses(rows, "model")
    keep = (
        "decisions",
        "moves",
        "hold_accuracy",
        "model_accuracy",
        "market_accuracy",
        "model_log_loss",
        "market_log_loss",
    )
    found = df.measure(rows)
    return {
        "group": group,
        "prices": prices,
        "lead": rows.lead.iloc[0],
        **{k: found[k] for k in keep},
        "p_market": df.chance(gain, rows.target),
    }


def main():
    calendar, rates, economy = df.load()
    out = []
    window = df.LOCKED["window"]
    for prices, chosen in (("bank bills", rates), ("swaps", swap_rates(rates))):
        table = df.build_table(calendar, chosen, economy, window, SPAN[1])
        for lead in df.LEADS:
            rows = df.compare(table, lead, *SPAN)
            out.append(line(rows[rows.bank == "AU"], prices, "Australia to 2022"))
    table = df.build_table(calendar, rates, economy, window)
    for lead in df.LEADS:
        rows = df.compare(table, lead, *df.TEST)
        out.append(line(rows[rows.bank == "US"], "Treasury bills", "United States"))
        out.append(line(rows[rows.bank == "UK"], "swaps", "United Kingdom"))
    frame = pd.DataFrame(out)
    frame.to_csv(df.OUT / "swap_check.csv", index=False, float_format="%.10g")
    print(frame.round(3).to_string())


if __name__ == "__main__":
    main()
