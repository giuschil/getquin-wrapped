#!/usr/bin/env python3
"""Build an animated, Spotify-Wrapped-style story from a getquin portfolio.

Usage:
    python3 build_wrapped.py data.json wrapped.html [--privacy | --social]

--privacy hides every money amount and keeps only percentages and counts:
useful to share the Wrapped on the getquin feed.
--social: for Instagram. No value, no amounts or percentages, holding names
half-masked. The only figure is the overall gain, rounded (e.g. +9k).

The data.json schema is in references/schema.md.
"""
import json, sys, html, statistics
from collections import defaultdict

MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August",
          "September", "October", "November", "December"]

def num(n, dec=0):
    s = f"{abs(n):,.{dec}f}"
    return ("-" if n < 0 else "") + s

def pct(x, dec=1, sign=True):
    s = num(x, dec)
    return ("+" if sign and x > 0 else "") + s + "%"

def esc(s):
    return html.escape(str(s))

def month_name(m):
    """'2026-05' -> 'May 2026'."""
    try:
        y, mm = m.split("-")[:2]
        return f"{MONTHS[int(mm) - 1]} {y}"
    except Exception:
        return m

class Fmt:
    def __init__(self, cur, privacy):
        self.cur, self.privacy = cur, privacy
    def money(self, x, sign=False):
        if self.privacy:
            return "•••"
        p = ("+" if x > 0 else "−" if x < 0 else "") if sign else ("−" if x < 0 else "")
        return f"{p}{self.cur}{num(abs(x))}"
    def count(self, x, sign=False):
        """Big animated number. In privacy mode it becomes static text."""
        if self.privacy:
            return "•••"
        p = ("+" if x > 0 else "−" if x < 0 else "") if sign else ("−" if x < 0 else "")
        return f'<span data-count="{round(abs(x))}" data-pre="{esc(p + self.cur)}"></span>'

PALETTE = [("#111", "#fff"), ("#2340ff", "#fff"), ("#ffd23f", "#141414"), ("#141414", "#fff"),
           ("#ff5a3c", "#fff"), ("#00a19a", "#fff"), ("#141414", "#fff"), ("#2340ff", "#fff"),
           ("#ffd23f", "#141414"), ("#00a19a", "#fff"), ("#111", "#fff")]

def bar(label, w, val, color):
    return (f'<div class="row" style="color:{color}"><span>{esc(label)}</span>'
            f'<div class="tr"><span data-w="{max(2, min(100, round(w)))}"></span></div><b>{val}</b></div>')

def style(median_days, n_sold, n_held):
    if n_sold == 0 or (n_sold < n_held / 3 and (median_days or 999) > 180):
        return "Buy-and-hold.", "You buy and keep: time does the work for you."
    if median_days is not None and median_days <= 30:
        return "Tactical.", "In, cash out, out. Your portfolio changes face often."
    if median_days is not None and median_days <= 180:
        return "Swing trader.", "You hold for a few months, then rotate."
    return "Patient.", "You do sell, but only after sleeping on it for a long time."

DEFAULT_TITLE = "Your year in the markets"

def build(d, privacy=False):
    F = Fmt(d.get("currency", "€"), privacy)
    hold = d.get("holdings", [])
    sold = d.get("sold", [])
    divp = d.get("dividend_payments", [])
    tv, inv = d["total_value"], d["invested_capital"]
    tr = d.get("total_return", d.get("price_gain", 0) + d.get("dividends", 0) + d.get("realized_gain", 0) - d.get("transaction_costs", 0))
    ret_pct = tr / inv * 100 if inv else 0
    cash = d.get("cash", 0) or 0
    for h in hold:
        h["pl"] = h["value"] - h["cost"]
    slides = []

    def slide(body, extra=""):
        bg, fg = PALETTE[len(slides) % len(PALETTE)]
        slides.append(f'<section class="slide" style="background:{bg};color:{fg}">{extra}{body}</section>')

    # 1 intro
    when = d.get("date", "")
    slide(f'''<div class="k rise">{esc(d.get("portfolio_name","Portfolio"))} · getquin · {esc(when)}</div>
<h2 class="big rise d1" style="font-size:clamp(40px,12vmin,60px)">{esc(d.get("title", DEFAULT_TITLE))}</h2>
<p class="rise d2">{len(hold)} holdings in the portfolio{f", {len(sold)} already sold" if sold else ""}. Let's see how it went.</p>''',
          '<div class="blob" style="width:340px;height:340px;background:#2340ff;top:-60px;right:-120px"></div>'
          '<div class="blob" style="width:260px;height:260px;background:#ff5a3c;bottom:-40px;left:-90px"></div>')

    # 2 value
    cash_line = ""
    if tv and not privacy:
        cash_line = f'<p class="small rise d3">Cash: {F.money(cash)} ({pct(cash/tv*100, 1, False)} of the total).</p>'
    elif tv:
        cash_line = f'<p class="small rise d3">Cash: {pct(cash/tv*100, 1, False)} of the total.</p>'
    slide(f'''<div class="k rise">Today your portfolio is worth</div>
<div class="big num rise d1">{F.count(tv) if not privacy else pct((tv/inv-1)*100) if inv else "•••"}</div>
<p class="rise d2">{"against <b>" + F.money(inv) + "</b> of invested capital." if not privacy else "compared with the capital you put in."}</p>{cash_line}''')

    # 3 return
    extra_kpi = ""
    kpis = []
    if d.get("twr") is not None:
        kpis.append(f'<div><div class="big">{pct(d["twr"])}</div><div class="small">TWR: your skill, regardless of when you deposited</div></div>')
    if d.get("irr") is not None:
        kpis.append(f'<div><div class="big">{pct(d["irr"])}</div><div class="small">IRR: also counts when you put the money in</div></div>')
    if kpis:
        extra_kpi = f'<div class="grid2 rise d3">{"".join(kpis)}</div>'
    head = F.count(tr, sign=True) if not privacy else pct(ret_pct)
    slide(f'''<div class="k rise">Total return</div>
<div class="big num rise d1">{head}</div>
<p class="rise d2"><b>{pct(ret_pct)}</b> on invested capital. Prices, dividends and closed sales, all together.</p>{extra_kpi}''')

    # 4 breakdown
    parts = [("Closed sales", d.get("realized_gain", 0), "#ff5a3c"),
             ("Current price", d.get("price_gain", 0), "#2fd3c8"),
             ("Dividends", d.get("dividends", 0), "#ffd23f"),
             ("Fees", -abs(d.get("transaction_costs", 0)), "#ff7eb6")]
    parts = [p for p in parts if p[1]]
    if parts:
        mx = max(abs(p[1]) for p in parts)
        gross = sum(p[1] for p in parts if p[1] > 0) or 1
        top = max(parts, key=lambda p: p[1])
        share = top[1] / gross * 100
        how = {"Closed sales": "by selling", "Current price": "from the holdings you keep", "Dividends": "from dividends"}
        h = f"{num(share)}% of it came {how.get(top[0], '')}" if top[1] > 0 else "An uphill year"
        rows = "".join(bar(n, abs(v) / mx * 100, (F.money(v, True) if not privacy else pct(v / inv * 100)), c) for n, v, c in parts)
        slide(f'''<div class="k rise">Where the return comes from</div>
<h2 class="big rise d1">{esc(h)}</h2><div class="rise d2">{rows}</div>
<p class="small rise d3">Fees are the ones recorded on getquin: if you don't track them all, the real ones are higher.</p>''')

    # 5 style
    if sold:
        days = [s["days"] for s in sold if s.get("days")]
        med = statistics.median(days) if days else None
        wins = sum(1 for s in sold if s["gain"] > 0)
        loss = sum(1 for s in sold if s["gain"] < 0)
        even = len(sold) - wins - loss
        fast = sum(1 for x in days if x <= 7)
        name, sub = style(med, len(sold), len(hold))
        cells = [f'<div><div class="big">{len(sold)}</div><div class="small">positions fully closed</div></div>',
                 f'<div><div class="big">{wins}</div><div class="small">closed at a gain ({loss} at a loss{f", {even} even" if even else ""})</div></div>']
        if med is not None:
            cells += [f'<div><div class="big">{num(med)} days</div><div class="small">median holding period</div></div>',
                      f'<div><div class="big">{fast}</div><div class="small">exits within a week</div></div>']
        slide(f'''<div class="k rise">Your style</div>
<h2 class="big rise d1" style="font-size:clamp(34px,10vmin,54px)">{esc(name)}</h2>
<p class="rise d1">{esc(sub)}</p><div class="grid2 rise d2">{"".join(cells)}</div>''')

        best = max(sold, key=lambda s: s["gain"])
        if best["gain"] > 0:
            podium = sorted([s for s in sold if s["gain"] > 0], key=lambda s: -s["gain"])[1:3]
            pod = ""
            if podium:
                def g(s):
                    if not privacy: return F.money(s['gain'], True)
                    return pct(s['gain_pct']) if s.get('gain_pct') is not None else ""
                pod = " Also on the podium: " + " and ".join(f"<b>{esc(s['name'])} {g(s)}</b>".replace(" </b>", "</b>") for s in podium) + "."
            dd = f"in <b>{best['days']} days</b>" if best.get("days") else ""
            pp = f", {pct(best['gain_pct'])}" if best.get("gain_pct") is not None else ""
            slide(f'''<div class="k rise">Trade of the year</div>
<h2 class="big rise d1">{esc(best["name"])}</h2>
<div class="big num rise d2">{F.count(best["gain"], True) if not privacy else (pct(best["gain_pct"]) if best.get("gain_pct") is not None else "🏆")}</div>
<p class="rise d3">{dd}{pp}.{pod}</p>''')

        worst = min(sold, key=lambda s: s["gain"])
        if worst["gain"] < 0:
            tot = sum(s["gain"] for s in sold)
            without = tot - worst["gain"]
            note = ""
            if not privacy:
                note = (f'<p class="small rise d4">Without it, your {len(sold)} closed positions would total '
                        f'{F.money(without, True)} instead of {F.money(tot, True)}.</p>')
            dd = f"after <b>{worst['days']} days</b>." if worst.get("days") else ""
            slide(f'''<div class="k rise">Lesson of the year</div>
<h2 class="big rise d1">{esc(worst["name"])}</h2>
<div class="big num rise d2" style="color:#ff7eb6">{F.count(worst["gain"], True) if not privacy else (pct(worst["gain_pct"]) if worst.get("gain_pct") is not None else "📉")}</div>
<p class="rise d3">{dd}</p>{note}''',
                  '<div class="blob" style="width:300px;height:300px;background:#c0c6d4;top:-80px;left:-100px;opacity:.25"></div>')

    # 8 winners / laggards
    if hold:
        up = sorted([h for h in hold if h["pl"] > 0], key=lambda h: -h["pl"])[:5]
        dn = sorted([h for h in hold if h["pl"] < 0], key=lambda h: h["pl"])[:4]
        mx = max([abs(h["pl"]) for h in up + dn] or [1])
        def lab(h):
            return F.money(h["pl"], True) if not privacy else pct(h["pl"] / h["cost"] * 100 if h["cost"] else 0)
        body = '<div class="k rise">Your portfolio champions</div>'
        body += '<div class="rise d1">' + "".join(bar(h["name"], abs(h["pl"]) / mx * 100, lab(h), "#ffd23f") for h in up) + "</div>"
        if dn:
            body += '<div class="k rise d2" style="margin-top:10px">And the ones not working yet</div>'
            body += '<div class="rise d3">' + "".join(bar(h["name"], abs(h["pl"]) / mx * 100, lab(h), "#ff7eb6") for h in dn) + "</div>"
        body += '<p class="small rise d4">Gain on the current lot: if you sold and bought back, earlier rounds are in closed sales.</p>'
        slide(body)

    # 9 composition
    if hold:
        g = defaultdict(float)
        for h in hold:
            g[h.get("group") or h["name"]] += h["value"]
        if cash:
            g["Cash"] += cash
        grp = sorted(g.items(), key=lambda x: -x[1])[:5]
        top = grp[0]
        tw = top[1] / tv * 100
        colors = ["#2340ff", "#ff5a3c", "#00a19a", "#8a6d00", "#7a3cff"]
        rows = "".join(bar(n, v / tv * 100, pct(v / tv * 100, 0, False), colors[i]) for i, (n, v) in enumerate(grp))
        biggest = max(hold, key=lambda h: h["value"])
        top3 = sum(sorted((h["value"] for h in hold), reverse=True)[:3]) / tv * 100
        slide(f'''<div class="k rise">What it looks like today</div>
<h2 class="big rise d1">{num(tw)}% of it is {esc(top[0])}</h2>
<div class="rise d2">{rows}</div>
<p class="rise d3">Your 3 biggest holdings weigh <b>{num(top3)}%</b>. The largest is <b>{esc(biggest["name"])}</b> ({pct(biggest["value"]/tv*100, 1, False)}).</p>''')

    # 10 dividends
    if d.get("dividends", 0) > 0:
        extra = ""
        if divp:
            by = defaultdict(float); bym = defaultdict(float)
            for p in divp:
                by[p["name"]] += p["amount"]
                if p.get("month"):
                    bym[p["month"]] += p["amount"]
            pills = "".join(f'<span class="pill">{esc(n)}{"" if privacy else " " + F.money(v)}</span>' for n, v in sorted(by.items(), key=lambda x: -x[1])[:6])
            mline = ""
            if bym:
                m, v = max(bym.items(), key=lambda x: x[1])
                mline = f'<p class="rise d2">Richest month: <b>{esc(month_name(m))}</b>{"" if privacy else ", " + F.money(v)}. Most generous payers:</p>'
            extra = f'{mline}<div class="rise d3">{pills}</div>'
        yld = f'<p class="small rise d4">Equal to {pct(d["dividends"]/inv*100, 1, False)} of invested capital.</p>' if inv else ""
        slide(f'''<div class="k rise">Dividends received</div>
<div class="big num rise d1">{F.count(d["dividends"]) if not privacy else pct(d["dividends"]/inv*100, 1, False) if inv else ""}</div>{extra}{yld}''')

    # 11 summary
    cells = [("value", F.money(tv)), ("on capital", pct(ret_pct))]
    if d.get("twr") is not None:
        cells.append(("TWR", pct(d["twr"])))
    if sold:
        w = sum(1 for s in sold if s["gain"] > 0)
        cells.append(("sales at a gain", f"{num(w/len(sold)*100)}%"))
        b = max(sold, key=lambda s: s["gain"]); l = min(sold, key=lambda s: s["gain"])
        if b["gain"] > 0: cells.append(("best trade", b["name"]))
        if l["gain"] < 0: cells.append(("costliest lesson", l["name"]))
    if privacy:
        cells = [c for c in cells if c[1] != "•••"]
    grid = "".join(f'<div><div class="big">{esc(v)}</div><div class="small">{esc(k)}</div></div>' for k, v in cells[:6])
    slide(f'''<div class="k rise">Your year, in one card</div>
<div class="grid2 rise d1">{grid}</div>
<p class="small rise d2">getquin data as of {esc(when)}. A reading of the numbers, not financial advice. With less than 2–3 years of history, beating the market cannot yet be told apart from luck.</p>
<p class="small rise d3">Made with the getquin-wrapped skill.</p>''',
          '<div class="blob" style="width:320px;height:320px;background:#ffd23f;bottom:-120px;right:-100px;opacity:.5"></div>')

    title = esc(d.get("title", DEFAULT_TITLE))
    return TEMPLATE.replace("{{TITLE}}", title).replace("{{SLIDES}}", "\n".join(slides))

KEEP = {"ETF", "ETC", "ADR", "ETP", "S&P", "MSCI", "2x", "3x"}

def mask(name):
    """Half-mask a name: you can guess it, but not read it. 'Amazon' -> 'Am•••n'."""
    out = []
    for w in str(name).split():
        if w in KEEP or len(w) <= 2:
            out.append(w)
        elif len(w) <= 4:
            out.append(w[0] + "•" * (len(w) - 2) + w[-1])
        else:
            out.append(w[:2] + "•" * (len(w) - 3) + w[-1])
    return " ".join(out)

def kfmt(x):
    """+9208 -> '+9k'. The only figure shown in social mode."""
    sgn = "+" if x >= 0 else "−"
    a = abs(x)
    if a >= 1_000_000:
        return f"{sgn}{int(a // 1_000_000)}M"
    if a >= 1000:
        return f"{sgn}{int(a // 1000)}k"
    return f"{sgn}{int(a)}"

def build_social(d):
    """Version to post: no amounts, no percentages, masked names.
    The only figure is the overall gain rounded to thousands."""
    hold = d.get("holdings", []); sold = d.get("sold", []); divp = d.get("dividend_payments", [])
    tr = d.get("total_return", d.get("price_gain", 0) + d.get("dividends", 0) + d.get("realized_gain", 0) - d.get("transaction_costs", 0))
    for h in hold:
        h["pl"] = h["value"] - h["cost"]
    slides = []
    def slide(body, extra=""):
        bg, fg = PALETTE[len(slides) % len(PALETTE)]
        slides.append(f'<section class="slide" style="background:{bg};color:{fg}">{extra}{body}</section>')
    def nobar(label, w, color):
        return (f'<div class="row" style="grid-template-columns:7.5em minmax(0,1fr)"><span>{esc(label)}</span>'
                f'<div class="tr"><span data-w="{max(3, min(100, round(w)))}" style="background:{color}"></span></div></div>')

    slide(f'<div class="k rise">{esc(d.get("portfolio_name","Portfolio"))} · getquin</div>'
          f'<h2 class="big rise d1" style="font-size:clamp(40px,12vmin,60px)">{esc(d.get("title", DEFAULT_TITLE))}</h2>'
          '<p class="rise d2">No figures, just the story. Let\'s see how it went.</p>',
          '<div class="blob" style="width:340px;height:340px;background:#2340ff;top:-60px;right:-120px"></div>'
          '<div class="blob" style="width:260px;height:260px;background:#ff5a3c;bottom:-40px;left:-90px"></div>')

    slide('<div class="k rise">Overall gain</div>'
          f'<div class="big rise d1" style="font-size:clamp(90px,34vmin,170px);line-height:.9">{kfmt(tr)}</div>'
          '<p class="rise d2">Prices, dividends and closed sales, all together.</p>')

    parts = [("Closed sales", d.get("realized_gain", 0), "#ff5a3c"), ("Current price", d.get("price_gain", 0), "#2fd3c8"),
             ("Dividends", d.get("dividends", 0), "#ffd23f"), ("Fees", -abs(d.get("transaction_costs", 0)), "#ff7eb6")]
    parts = [p for p in parts if p[1]]
    if parts:
        mx = max(abs(p[1]) for p in parts); gross = sum(p[1] for p in parts if p[1] > 0) or 1
        top = max(parts, key=lambda p: p[1]); sh = top[1] / gross
        how = {"Closed sales": "by selling", "Current price": "from the holdings you keep", "Dividends": "from dividends"}.get(top[0], "")
        q = "More than half" if sh > 0.5 else "The biggest slice"
        rows = "".join(nobar(n, abs(v) / mx * 100, c) for n, v, c in parts)
        slide(f'<div class="k rise">Where it comes from</div><h2 class="big rise d1">{q} came {how}</h2>'
              f'<div class="rise d2">{rows}</div>')

    if sold:
        days = [x["days"] for x in sold if x.get("days")]
        med = statistics.median(days) if days else None
        name, sub = style(med, len(sold), len(hold))
        wins = sum(1 for x in sold if x["gain"] > 0); loss = sum(1 for x in sold if x["gain"] < 0)
        wl = "More wins than losses." if wins > loss else "More losses than wins: lessons learned." if loss > wins else "Wins and losses even."
        slide('<div class="k rise">Your style</div>'
              f'<h2 class="big rise d1" style="font-size:clamp(36px,11vmin,56px)">{esc(name)}</h2>'
              f'<p class="rise d2">{esc(sub)}</p><p class="rise d3"><b>{wl}</b></p>')

        best = max(sold, key=lambda x: x["gain"])
        if best["gain"] > 0:
            podium = sorted([x for x in sold if x["gain"] > 0], key=lambda x: -x["gain"])[1:3]
            fast = " in just a few days" if best.get("days") and best["days"] <= 7 else ""
            pod = (" Also on the podium: " + " and ".join(f"<b>{esc(mask(x['name']))}</b>" for x in podium) + ".") if podium else ""
            slide('<div class="k rise">Trade of the year</div>'
                  f'<h2 class="big rise d1" style="font-size:clamp(40px,12vmin,62px)">{esc(mask(best["name"]))}</h2>'
                  f'<p class="rise d2">The best sale{fast}.{pod}</p>')

        worst = min(sold, key=lambda x: x["gain"])
        if worst["gain"] < 0:
            others = sum(-x["gain"] for x in sold if x["gain"] < 0 and x is not worst)
            line = "On its own it cost more than all the other losses combined." if -worst["gain"] > others else "The heaviest loss among the sales."
            line2 = " It was also the one held the longest." if days and worst.get("days") == max(days) else ""
            slide('<div class="k rise">Lesson of the year</div>'
                  f'<h2 class="big rise d1" style="font-size:clamp(40px,12vmin,62px);color:#ff7eb6">{esc(mask(worst["name"]))}</h2>'
                  f'<p class="rise d2">{line}{line2}</p>',
                  '<div class="blob" style="width:300px;height:300px;background:#c0c6d4;top:-80px;left:-100px;opacity:.25"></div>')

    if hold:
        up = sorted([h for h in hold if h["pl"] > 0], key=lambda h: -h["pl"])[:5]
        dn = sorted([h for h in hold if h["pl"] < 0], key=lambda h: h["pl"])[:4]
        mx = max([abs(h["pl"]) for h in up + dn] or [1])
        body = '<div class="k rise">Your portfolio champions</div><div class="rise d1">'
        body += "".join(nobar(mask(h["name"]), abs(h["pl"]) / mx * 100, "#ffd23f") for h in up) + "</div>"
        if dn:
            body += '<div class="k rise d2" style="margin-top:10px">And the ones not working yet</div><div class="rise d3">'
            body += "".join(nobar(mask(h["name"]), abs(h["pl"]) / mx * 100, "#ff7eb6") for h in dn) + "</div>"
        slide(body)

        g = defaultdict(float)
        for h in hold:
            g[h.get("group") or "Other"] += h["value"]
        grp = sorted(g.items(), key=lambda x: -x[1])[:5]
        colors = ["#ffd23f", "#ff5a3c", "#2fd3c8", "#ffffff", "#ff7eb6"]
        rows = "".join(nobar(n, v / grp[0][1] * 100, colors[i]) for i, (n, v) in enumerate(grp))
        slide(f'<div class="k rise">What it looks like today</div><h2 class="big rise d1">The biggest piece: {esc(grp[0][0])}</h2>'
              f'<div class="rise d2">{rows}</div>')

    if d.get("dividends", 0) > 0 and divp:
        by = defaultdict(float); bym = defaultdict(float)
        for x in divp:
            by[x["name"]] += x["amount"]
            if x.get("month"):
                bym[x["month"]] += x["amount"]
        mline = ""
        if bym:
            m = max(bym.items(), key=lambda x: x[1])[0]
            try:
                mline = f'<h2 class="big rise d1">Richest month: {MONTHS[int(m.split("-")[1]) - 1]}</h2>'
            except Exception:
                pass
        pills = "".join(f'<span class="pill">{esc(mask(n))}</span>' for n, v in sorted(by.items(), key=lambda x: -x[1])[:6])
        slide(f'<div class="k rise">Dividends</div>{mline}<p class="rise d2">Most generous payers:</p><div class="rise d3">{pills}</div>')

    cells = [("overall gain", kfmt(tr))]
    if sold:
        days = [x["days"] for x in sold if x.get("days")]
        cells.append(("style", style(statistics.median(days) if days else None, len(sold), len(hold))[0].rstrip(".")))
        b = max(sold, key=lambda x: x["gain"]); l = min(sold, key=lambda x: x["gain"])
        if b["gain"] > 0: cells.append(("best trade", mask(b["name"])))
        if l["gain"] < 0: cells.append(("costliest lesson", mask(l["name"])))
    grid = "".join(f'<div><div class="big">{esc(v)}</div><div class="small">{esc(k)}</div></div>' for k, v in cells)
    slide(f'<div class="k rise">Your year, in one card</div><div class="grid2 rise d1">{grid}</div>'
          '<p class="small rise d2">Data from getquin. A reading of the numbers, not financial advice.</p>'
          '<p class="small rise d3">Made with the getquin-wrapped skill.</p>',
          '<div class="blob" style="width:320px;height:320px;background:#ffd23f;bottom:-120px;right:-100px;opacity:.5"></div>')
    title = esc(d.get("title", DEFAULT_TITLE))
    return TEMPLATE.replace("{{TITLE}}", title).replace("{{SLIDES}}", "\n".join(slides))


TEMPLATE = r'''<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{{TITLE}} · Wrapped</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Unbounded:wght@600;800&family=Inter:wght@400;600&display=swap" rel="stylesheet">
<style>
:root{color-scheme:dark}
*{box-sizing:border-box;min-width:0}
html,body{height:100%}
body{margin:0;background:#0b0b0f;color:#fff;font:16px/1.5 Inter,system-ui,sans-serif;display:grid;place-items:center;overflow:hidden;-webkit-tap-highlight-color:transparent}
.big{font-family:Unbounded,Inter,sans-serif;font-weight:800;line-height:1.02;letter-spacing:-.02em}
.story{position:relative;width:min(100vw,calc(100dvh*9/16));height:min(100dvh,calc(100vw*16/9));overflow:hidden;border-radius:clamp(0px,2vw,22px);box-shadow:0 30px 80px #0008;isolation:isolate}
.bars{position:absolute;top:12px;left:12px;right:12px;display:flex;gap:4px;z-index:5}
.bars i{flex:1;height:3px;border-radius:3px;background:#ffffff44;overflow:hidden}
.bars i b{display:block;height:100%;width:0;background:#fff}
.slide{position:absolute;inset:0;padding:56px 26px 30px;display:flex;flex-direction:column;justify-content:center;gap:14px;opacity:0;pointer-events:none;transition:opacity .35s;overflow:hidden;isolation:isolate}
.slide.on{opacity:1}
.k{font-weight:600;font-size:15px;opacity:.85}
.slide h2{margin:0;font-size:clamp(26px,7vmin,40px);text-wrap:balance}
.slide p{margin:0;font-size:16px;max-width:34ch}
.num{font-size:clamp(44px,14vmin,76px);white-space:nowrap}
.small{font-size:13px;opacity:.75}
.on .rise{animation:rise .7s cubic-bezier(.2,.8,.2,1) both}
.on .d1{animation-delay:.25s}.on .d2{animation-delay:.6s}.on .d3{animation-delay:1s}.on .d4{animation-delay:1.4s}
@keyframes rise{from{opacity:0;transform:translateY(28px)}to{opacity:1;transform:none}}
.row{display:grid;grid-template-columns:7.5em minmax(0,1fr) auto;gap:8px;align-items:center;font-size:14px;margin:5px 0}
.row>span{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.row .tr{height:22px;border-radius:6px;background:#ffffff22;overflow:hidden}
.row .tr span{display:block;height:100%;width:0;border-radius:6px;background:currentColor;transition:width 1.1s cubic-bezier(.2,.8,.2,1)}
.row b{font-variant-numeric:tabular-nums;white-space:nowrap}
.blob{position:absolute;border-radius:50%;opacity:.9;z-index:-1}
.on .blob{animation:float 9s ease-in-out infinite alternate}
@keyframes float{to{transform:translate(20px,-30px) scale(1.12)}}
.nav{position:absolute;inset:0;display:grid;grid-template-columns:1fr 2fr;z-index:4}
.nav button{background:none;border:0;cursor:pointer}
.nav button:focus-visible{outline:3px solid #fff8;outline-offset:-6px}
.pill{display:inline-block;padding:6px 12px;border-radius:99px;background:#0003;font-size:14px;margin:3px 4px 3px 0}
.grid2{display:grid;grid-template-columns:1fr 1fr;gap:10px}
.grid2>div{background:#0002;border-radius:14px;padding:12px}
.grid2 .big{font-size:clamp(17px,5vmin,24px);overflow-wrap:anywhere}
.hint{position:absolute;bottom:12px;left:0;right:0;text-align:center;font-size:12px;opacity:.6;z-index:3;transition:opacity .5s}
@media (prefers-reduced-motion:reduce){*,*::before,*::after{animation:none!important;transition:none!important}}
</style></head><body>
<div class="story" id="story"><div class="bars" id="bars"></div>
{{SLIDES}}
<div class="nav"><button id="prev" aria-label="Previous slide"></button><button id="next" aria-label="Next slide"></button></div>
<div class="hint" id="hint">tap right to go forward · hold to pause</div></div>
<script>
{
const slides=[...document.querySelectorAll('.slide')],bars=document.getElementById('bars');
bars.innerHTML=slides.map(()=>'<i><b></b></i>').join('');
const fills=[...bars.querySelectorAll('b')],DUR=6500,reduce=matchMedia('(prefers-reduced-motion: reduce)').matches;
let cur=0,t0=0,elapsed=0,paused=false,hold=0,held=false;
const fmt=n=>String(Math.round(n)).replace(/\B(?=(\d{3})+(?!\d))/g,',');
function animate(sl){
  sl.querySelectorAll('[data-count]').forEach(el=>{const end=+el.dataset.count,pre=el.dataset.pre||'';
    if(reduce){el.textContent=pre+fmt(end);return}
    const s=performance.now(),step=now=>{const p=Math.min((now-s)/1300,1);el.textContent=pre+fmt(end*(1-Math.pow(1-p,3)));if(p<1&&sl.classList.contains('on'))requestAnimationFrame(step)};
    el.textContent=pre+'0';requestAnimationFrame(step)});
  sl.querySelectorAll('[data-w]').forEach(el=>{el.style.width='0';setTimeout(()=>{el.style.width=el.dataset.w+'%'},400)});
}
function show(i){cur=Math.max(0,Math.min(slides.length-1,i));slides.forEach((s,k)=>s.classList.toggle('on',k===cur));fills.forEach((f,k)=>f.style.width=k<cur?'100%':'0');elapsed=0;t0=performance.now();animate(slides[cur])}
function tick(now){if(!paused)elapsed+=now-t0;t0=now;const p=Math.min(elapsed/DUR,1);fills[cur].style.width=p*100+'%';if(p>=1&&cur<slides.length-1)show(cur+1);requestAnimationFrame(tick)}
document.getElementById('next').addEventListener('click',()=>{if(!held)show(cur+1)});
document.getElementById('prev').addEventListener('click',()=>{if(!held)show(cur-1)});
const st=document.getElementById('story');
st.addEventListener('pointerdown',()=>{held=false;hold=setTimeout(()=>{paused=true;held=true},250)});
st.addEventListener('pointerup',()=>{clearTimeout(hold);paused=false;setTimeout(()=>{held=false},0)});
st.addEventListener('pointerleave',()=>{clearTimeout(hold);paused=false});
document.addEventListener('keydown',e=>{if(e.key==='ArrowRight')show(cur+1);if(e.key==='ArrowLeft')show(cur-1);if(e.key===' '){paused=!paused;e.preventDefault()}});
setTimeout(()=>{document.getElementById('hint').style.opacity=0},5000);
show(0);requestAnimationFrame(tick);
}
</script></body></html>'''

if __name__ == "__main__":
    if len(sys.argv) < 3:
        print(__doc__); sys.exit(1)
    with open(sys.argv[1], encoding="utf-8") as f:
        data = json.load(f)
    out = build_social(data) if "--social" in sys.argv else build(data, privacy="--privacy" in sys.argv)
    with open(sys.argv[2], "w", encoding="utf-8") as f:
        f.write(out)
    n = out.count('<section class="slide"')
    print(f"OK: {sys.argv[2]} ({n} slides)")
