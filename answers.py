"""Works out campaign numbers, and answers plain questions about them from the data."""

import re

import pandas as pd

# name: (how it is shown, words people use, lower is better)
METRICS = {
    "ctr": ("click rate", r"ctr|click[- ]?(?:through )?rate", False),
    "cpc": ("cost per click", r"cpc|cost per click|cost of a click", True),
    "conversion_rate": ("conversion rate", r"conversion rate|converts?\b", False),
    "conversions": ("conversions", r"conversions?|sales", False),
    "impressions": ("impressions", r"impressions?|views?|reach", False),
    "clicks": ("clicks", r"clicks?", False),
    "spend": ("spend", r"spend|spent|cost|budget", False),
}
MONTHS = "january february march april may june july august september october november december"
HELP = "Ask about clicks, impressions, spend, CTR, CPC or conversions, by platform or by day."


def load(path) -> pd.DataFrame:
    data = pd.read_csv(path)
    data["Date"] = pd.to_datetime(data["Date"], format="%d-%m-%Y")
    return data


def summary(data: pd.DataFrame) -> dict:
    """Rates come from the totals. Averaging daily rates would count small days too much."""
    shown, clicks = data["Impressions"].sum(), data["Clicks"].sum()
    sales, spend = data["Conversions"].sum(), data["Spend ($)"].sum()
    return {
        "impressions": int(shown),
        "clicks": int(clicks),
        "conversions": int(sales),
        "spend": float(spend),
        "ctr": clicks / shown * 100 if shown else 0.0,
        "cpc": spend / clicks if clicks else 0.0,
        "conversion_rate": sales / clicks * 100 if clicks else 0.0,
    }


def show(metric: str, value: float) -> str:
    if metric in ("ctr", "conversion_rate"):
        return f"{value:.2f}%"
    if metric == "cpc":
        return f"${value:.2f}"
    return f"${value:,.0f}" if metric == "spend" else f"{value:,.0f}"


def by_platform(data: pd.DataFrame) -> pd.DataFrame:
    rows = [{"Platform": name, **summary(part)} for name, part in data.groupby("Platform")]
    return pd.DataFrame(rows)


def day(value: pd.Timestamp) -> str:
    return f"{value.day} {value:%B}"


def trend(data: pd.DataFrame, metric: str = "impressions") -> str:
    daily = data.groupby("Date")[["Impressions", "Clicks", "Conversions", "Spend ($)"]].sum()
    if len(daily) < 2:
        return "There is only one day of data here."
    values = [summary(daily.loc[[d]])[metric] for d in daily.index]
    first, last = values[0], values[-1]
    name = METRICS[metric][0].capitalize()
    change = (last - first) / first * 100 if first else 0
    word = "rose" if change > 0 else "fell"
    if abs(change) < 1:
        return f"{name} stayed level at about {show(metric, last)}."
    best = daily.index[values.index(max(values))]
    return (
        f"{name} {word} {abs(change):.0f}%, from {show(metric, first)} on {day(daily.index[0])} "
        f"to {show(metric, last)} on {day(daily.index[-1])}. The highest day was {day(best)}."
    )


def _find_date(question: str, data: pd.DataFrame):
    for number, name in enumerate(MONTHS.split(), 1):
        match = re.search(
            rf"\b(?:{name}|{name[:3]})\.? (\d{{1,2}})(?!\d)|\b(\d{{1,2}})(?:st|nd|rd|th)? (?:of )?"
            rf"(?:{name}|{name[:3]})\b",
            question,
        )
        if match:
            return int(match[1] or match[2]), number
    return None


def answer(question: str, data: pd.DataFrame) -> str:
    """Every number in the answer is calculated from `data`; nothing is prepared in advance."""
    question = question.lower()
    metric = next((m for m, (_, words, _) in METRICS.items() if re.search(words, question)), None)
    wanted = _find_date(question, data)
    platforms = [p for p in data["Platform"].unique() if p.lower() in question]
    where = ""
    if wanted:
        data = data[(data["Date"].dt.day == wanted[0]) & (data["Date"].dt.month == wanted[1])]
        if data.empty:
            return "There is no data for that day."
        where += f" on {day(data['Date'].iloc[0])}"
    if platforms:
        data = data[data["Platform"].isin(platforms)]
        if data.empty:
            return f"{' and '.join(platforms)} did not run{where}."
        where = f" on {' and '.join(platforms)}{where}"

    best = re.search(r"\b(best|top|highest|most|better|lowest|worst|least|cheapest)\b", question)
    if best and len(platforms) != 1:
        metric = metric or "conversions"
        name, _, low_is_good = METRICS[metric]
        lowest = best[1] in ("lowest", "least", "cheapest") or (
            (best[1] == "worst") != (low_is_good and best[1] in ("best", "top", "better", "worst"))
        )
        if re.search(r"\b(day|date|when)\b", question):
            groups = {day(d): summary(part)[metric] for d, part in data.groupby("Date")}
        else:
            groups = {p: summary(part)[metric] for p, part in data.groupby("Platform")}
        winner = (min if lowest else max)(groups, key=groups.get)
        word = "lowest" if lowest else "highest"
        return f"{winner} had the {word} {name}: {show(metric, groups[winner])}."
    if re.search(r"\b(trend|grow\w*|increas\w*|drop\w*|chang\w*|over time)\b", question):
        return trend(data, metric or "impressions")
    if len(platforms) > 1 and metric:
        parts = [
            f"{p} {show(metric, summary(data[data['Platform'] == p])[metric])}" for p in platforms
        ]
        return f"{METRICS[metric][0].capitalize()}: {', '.join(parts)}."
    if metric:
        name = METRICS[metric][0].capitalize()
        return f"{name}{where}: {show(metric, summary(data)[metric])}."
    return HELP
