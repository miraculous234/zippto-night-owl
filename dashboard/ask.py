"""Keyword-based "ask the data": no language model. Unknown words are refused, not guessed."""
import re

HELP = ('Try: "night margin in Mumbai", "AOV day", "which city has the worst night margin", '
        '"on time by city", "repeat rate night", "experiment lift", "forecast" or "what should we do".')
CITIES = {"bengaluru": "Bengaluru", "bangalore": "Bengaluru", "mumbai": "Mumbai", "bombay": "Mumbai",
          "gurugram": "Gurugram", "gurgaon": "Gurugram", "hyderabad": "Hyderabad"}
METRICS = [("net gmv", "Net GMV"), ("on time", "On-time %"), ("repeat", "Repeat rate"), ("refund", "Refund rate"),
           ("margin", "Margin per order"), ("profit", "Margin per order"), ("aov", "AOV"),
           ("average order value", "AOV"), ("gmv", "GMV"), ("orders", "Orders")]
KNOWN = set("""what whats is are the a an of in for on at to and how many much show me give tell per by which city cities
has have with night nights day days since before after launch all weeks net gmv time ontime repeat rate refund margin
profit aov average order value orders order delivery percent percentage worst best highest lowest most least negative
positive free control group""".split()) | set(CITIES)

def value(d, metric):
    if metric == "Orders": return len(d)
    if metric == "GMV": return d.gmv.sum()
    if metric == "Net GMV": return d.gmv.sum() - d.refund_amt.sum()
    if metric == "AOV": return d.gmv.mean()
    if metric == "On-time %": return 100 * d.on_time.mean()
    if metric == "Repeat rate": return 100 * d.customer_id.value_counts().ge(2).mean()
    if metric == "Refund rate": return 100 * d.refund_amt.sum() / d.gmv.sum()
    return (d.net_revenue - d.rider_cost - d.packaging_cost - d.night_store_cost).mean()

def show(v, metric):
    if metric == "Orders": return f"{v:,.0f}"
    if "%" in metric or "rate" in metric: return f"{v:.2f}%"
    return f"{'-' if v < 0 else ''}₹{abs(v):,.2f}"

def answer(question, orders, users):
    q = re.sub(r"[^a-z ]", " ", question.lower().replace("on-time", "on time").replace("'", ""))
    words = q.split()
    if not words: return HELP
    if "should" in words or "recommend" in q:
        return ("Charge ₹25 for night delivery. Keep Bengaluru and Mumbai, test fewer night stores in Gurugram "
                "and Hyderabad, and close nights there if that fails. The ₹25 city figures are estimates.")
    if "forecast" in words:
        by_city = {"Bengaluru": "1,198", "Mumbai": "1,110", "Gurugram": "640", "Hyderabad": "604"}
        asked = sorted({CITIES[w] for w in words if w in CITIES})
        text = "; ".join(f"{c} {by_city[c]}" for c in asked) if asked else "all cities about 3,550"
        return f"Forecast night orders a week for the next 4 weeks: {text}. Assumes price and coverage stay the same."
    if "lift" in words or "experiment" in words:
        night = orders[orders.since_launch & (orders.order_hour < 4)]
        per = night.experiment_group.value_counts() / users.experiment_group.value_counts()
        return (f"All cities, since launch: free delivery {per['free_delivery']:.3f} night orders per assigned user, "
                f"control {per['control']:.3f}, lift {100 * (per['free_delivery'] / per['control'] - 1):.1f}%. "
                "The weekly lift faded to about zero by week 8.")
    unknown = [w for w in words if w not in KNOWN]
    metric = next((m for key, m in METRICS if re.search(rf"\b{key}\b", q)), None)
    if unknown or not metric:
        why = f"I don't understand: {', '.join(unknown)}. " if unknown else "I couldn't find a measure. "
        return why + HELP

    if {"night", "day"} <= set(words):
        return " | ".join(answer(re.sub(rf"\b{other}\b", " ", q), orders, users) for other in ("day", "night"))

    d, scope = orders, []
    if "all weeks" in q: scope.append("all 16 weeks")
    elif "before" in words: d, scope = d[~d.since_launch], ["before launch"]
    else: d, scope = d[d.since_launch], ["since launch"]
    night, day = bool({"night", "nights"} & set(words)), bool({"day", "days"} & set(words))
    if night != day:
        d = d[(d.order_hour < 4) == night]; scope.append("night orders" if night else "day orders")
    for word, group in [("free", "free_delivery"), ("control", "control")]:
        if word in words and not ({"free", "control"} <= set(words)):
            d = d[d.experiment_group == group]; scope.append(f"{group} group")
    chosen = sorted({CITIES[w] for w in words if w in CITIES})
    if chosen: d = d[d.city.isin(chosen)]
    if d.empty: return "No orders match that question."
    label = f"{metric} ({', '.join(scope)})"

    ranked = {"which", "city", "cities"} & set(words) or len(chosen) > 1
    if ranked:
        values = {c: value(g, metric) for c, g in d.groupby("city")}
        low_first = bool({"worst", "lowest", "least", "negative"} & set(words))
        if "least negative" in q:
            low_first = False
        # for refund rate, "worst" means highest and "best" means lowest
        if metric == "Refund rate" and {"worst", "best"} & set(words):
            low_first = "best" in words
        rows = sorted(values.items(), key=lambda kv: kv[1], reverse=not low_first)
        return f"{label} by city: " + "; ".join(f"{c} {show(v, metric)}" for c, v in rows)
    return f"{label}{' in ' + chosen[0] if chosen else ''}: {show(value(d, metric), metric)}"
