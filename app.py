"""Web UI for harvestlink (standard library only).

Run:
    python app.py            # serves on http://127.0.0.1:8022
    python app.py --port 8080

Everything runs locally; all farmers, buyers, areas and prices are
DEMO DATA — fictional entries, not real people, places or market
prices.
"""

from __future__ import annotations

import argparse
import html
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from checker import (
    DEMO_NOTICE,
    best_matches_for_buyer,
    best_matches_for_farmer,
    find_buyers,
    find_farmers,
    find_matches,
    get_buyer,
    get_farmer,
    list_areas,
    list_produces,
    market_price,
    transport_cost,
)

PRODUCES = list_produces()
AREAS = list_areas()


def _fmt(n: float) -> str:
    if n < 0:
        return f"-₦{-n:,.0f}"
    return f"₦{n:,.0f}"


def _price_line(check) -> str:
    if check is None:
        return "no demo market price"
    sign = "+" if check.gap_ngn_per_kg > 0 else ""
    return (
        f"{_fmt(check.price_ngn_per_kg)}/kg vs market "
        f"{_fmt(check.market_price_ngn_per_kg)}/kg — <b>{check.verdict}</b> "
        f"({sign}{_fmt(check.gap_ngn_per_kg)}/kg, "
        f"{sign}{check.gap_percent:.1f}%)"
    )


def _match_table(matches) -> str:
    rows = "".join(
        "<tr><td>{:.1f}</td><td><a href=\"/?farmer={}\">{}</a> ({})</td>"
        "<td><a href=\"/?buyer={}\">{}</a> ({})</td>"
        "<td>{}</td><td>{:,.0f} kg</td><td>{:.1f} km</td><td>{}</td></tr>"
        .format(
            m.score,
            html.escape(m.farmer.id),
            html.escape(m.farmer.name),
            html.escape(m.farmer.area),
            html.escape(m.buyer.id),
            html.escape(m.buyer.name),
            html.escape(m.buyer.area),
            html.escape(m.farmer.produce),
            m.quantity_matched_kg,
            m.distance_km,
            html.escape(_fmt(m.transport_cost_ngn)),
        )
        for m in matches
    )
    return (
        "<table><tr><th>Score</th><th>Farmer</th><th>Buyer</th>"
        "<th>Produce</th><th>Matched</th><th>Distance</th>"
        "<th>Transport</th></tr>"
        f"{rows}</table>"
        f"<p><i>{html.escape(DEMO_NOTICE)}</i></p>"
    )


def _page(body: str) -> str:
    produce_options = "".join(
        f'<option value="{html.escape(p)}">{html.escape(p)}</option>'
        for p in PRODUCES
    )
    area_options = "".join(
        f'<option value="{html.escape(a)}">{html.escape(a)}</option>'
        for a in AREAS
    )
    produce_list = "".join(
        f"<li>{html.escape(p)} — demo market price "
        f"{html.escape(_fmt(market_price(p).price_ngn_per_kg))}/kg</li>"
        for p in PRODUCES
    )
    return f"""<!DOCTYPE html>
<html lang="en">
<head><meta charset="utf-8"><title>harvestlink</title>
<style>
body {{ font-family: sans-serif; max-width: 820px; margin: 2em auto; padding: 0 1em; }}
.banner {{ background: #fff3cd; border: 1px solid #d9a400; padding: 0.8em; font-weight: bold; }}
label {{ display: block; margin-top: 1em; font-weight: bold; }}
input, select {{ width: 100%; padding: 0.5em; margin-top: 0.25em; }}
button {{ margin-top: 1em; padding: 0.6em 1.2em; font-size: 1em; }}
table {{ border-collapse: collapse; width: 100%; margin-top: 1em; }}
th, td {{ border: 1px solid #ccc; padding: 0.5em; text-align: left; }}
th {{ background: #eee; }}
h2 {{ margin-top: 1.5em; }}
</style></head>
<body>
<h1>harvestlink</h1>
<p class="banner">{html.escape(DEMO_NOTICE)}</p>
<p>Match demo farmers to demo bulk buyers, check a price against the
demo market price, and see the estimated transport cost between
demo areas.</p>

<h2>Produces (demo market prices)</h2>
<ul>{produce_list}</ul>

<h2>Matches by produce</h2>
<form method="get" action="/">
  <label>Produce
    <select name="produce">{produce_options}</select></label>
  <button type="submit">Show matches</button>
</form>

<h2>Farmers and buyers by area</h2>
<form method="get" action="/">
  <label>Area
    <select name="area">{area_options}</select></label>
  <button type="submit">Show area</button>
</form>
{body}
</body></html>"""


def _farmer_detail(farmer) -> str:
    from checker import fair_price

    check = fair_price(farmer.produce, farmer.asking_price_ngn_per_kg)
    matches = best_matches_for_farmer(farmer.id)
    note = ""
    if matches:
        note = "<h3>Best buyers for this farmer</h3>" + _match_table(matches)
    return (
        f"<hr><h2>{html.escape(farmer.name)} ({html.escape(farmer.id)})</h2>"
        f"<p>Area: {html.escape(farmer.area)}<br>"
        f"Produce: {html.escape(farmer.produce)}<br>"
        f"Quantity available: {farmer.quantity_kg:,.0f} kg<br>"
        f"Harvest date: {html.escape(farmer.harvest_date)}<br>"
        f"Asking price: {_price_line(check)}</p>"
        f"{note}<p><a href=\"/\">Back to home</a></p>"
    )


def _buyer_detail(buyer) -> str:
    from checker import fair_price

    check = fair_price(buyer.produce, buyer.offered_price_ngn_per_kg)
    matches = best_matches_for_buyer(buyer.id)
    note = ""
    if matches:
        note = "<h3>Best farmers for this buyer</h3>" + _match_table(matches)
    return (
        f"<hr><h2>{html.escape(buyer.name)} ({html.escape(buyer.id)})</h2>"
        f"<p>Area: {html.escape(buyer.area)}<br>"
        f"Produce wanted: {html.escape(buyer.produce)}<br>"
        f"Quantity needed: {buyer.quantity_needed_kg:,.0f} kg<br>"
        f"Offered price: {_price_line(check)}</p>"
        f"{note}<p><a href=\"/\">Back to home</a></p>"
    )


def _area_view(area: str) -> str:
    farmers = find_farmers(area=area)
    buyers = find_buyers(area=area)
    if not farmers and not buyers:
        return "<hr><p>Nothing in that demo area.</p>"
    parts = [f"<hr><h2>{html.escape(area)}</h2>"]
    if farmers:
        parts.append("<h3>Farmers</h3><ul>" + "".join(
            f"<li><a href=\"/?farmer={html.escape(f.id)}\">"
            f"{html.escape(f.name)}</a> — {html.escape(f.produce)}, "
            f"{f.quantity_kg:,.0f} kg, "
            f"{html.escape(_fmt(f.asking_price_ngn_per_kg))}/kg</li>"
            for f in farmers) + "</ul>")
    if buyers:
        parts.append("<h3>Buyers</h3><ul>" + "".join(
            f"<li><a href=\"/?buyer={html.escape(b.id)}\">"
            f"{html.escape(b.name)}</a> — wants {html.escape(b.produce)}, "
            f"{b.quantity_needed_kg:,.0f} kg, "
            f"{html.escape(_fmt(b.offered_price_ngn_per_kg))}/kg</li>"
            for b in buyers) + "</ul>")
    return "".join(parts)


def _render(query: dict) -> str:
    if "farmer" in query:
        farmer = get_farmer(query["farmer"][0])
        if farmer is None:
            return "<hr><p>No farmer with that id.</p>"
        return _farmer_detail(farmer)
    if "buyer" in query:
        buyer = get_buyer(query["buyer"][0])
        if buyer is None:
            return "<hr><p>No buyer with that id.</p>"
        return _buyer_detail(buyer)
    if "produce" in query:
        produce = query["produce"][0]
        matches = find_matches(produce)
        if not matches:
            return "<hr><p>No matches for that produce.</p>"
        market = market_price(produce)
        return (
            f"<hr><h2>Matches for {html.escape(matches[0].farmer.produce)}"
            f" (best first)</h2>"
            f"<p>Demo market price: "
            f"{html.escape(_fmt(market.price_ngn_per_kg))}/kg</p>"
            + _match_table(matches)
        )
    if "area" in query:
        return _area_view(query["area"][0])
    return ""


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):  # keep the console quiet
        pass

    def do_GET(self) -> None:  # noqa: N802 - http.server naming
        parsed = urllib.parse.urlparse(self.path)
        query = urllib.parse.parse_qs(parsed.query)
        body = _render(query)
        data = _page(body).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


def main() -> None:
    parser = argparse.ArgumentParser(description="harvestlink web UI")
    parser.add_argument("--port", type=int, default=8022)
    parser.add_argument("--host", default="127.0.0.1")
    args = parser.parse_args()
    server = ThreadingHTTPServer((args.host, args.port), Handler)
    print(f"Serving on http://{args.host}:{args.port} — press Ctrl+C to stop")
    server.serve_forever()


if __name__ == "__main__":
    main()
