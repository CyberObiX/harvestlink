# harvestlink

Farmers harvest and watch produce rot for lack of a buyer; buyers
can't find supply. HarvestLink matches farmers directly to bulk
buyers — by produce, area and quantity — with a match score per pair,
fair-price guidance against a demo market price, and a transport
note (distance and estimated cost between demo areas).

> **DEMO DATA — all farmers, buyers, areas and prices are fictional
> examples, not real people, places or market prices.** Every name,
> area and price in this project was invented for demonstration and
> must not be used to buy, sell, or plan a real trade.

## The problem

A farmer with 800 kg of tomatoes and a buyer 70 km away who needs
1,000 kg may never meet. There is no shared list of who has what,
where, or what a fair price is — so produce rots in one place while
buyers go short in another.

This tool makes the match visible on a small demo dataset: which
farmers and buyers line up, how good each pairing is, whether each
side's price is fair against the demo market price, and what moving
the produce would roughly cost.

## What it does

| Feature | What you get |
| --- | --- |
| Match farmers to buyers | Pairs for the same produce, ranked by a 0–100 match score (price fit, quantity fit, distance) |
| Fair-price guidance | An asking or offered price compared with the demo market price — BELOW MARKET / FAIR / ABOVE MARKET, with the gap in ₦/kg and % |
| Transport note | Distance between the two demo areas and an estimated transport cost from the demo rate (₦250 per tonne-km) |
| Search | Farmers and buyers by produce or area; detail for one farmer or buyer with their best matches |

The demo dataset covers 8 produces (tomatoes, rice, maize, yam,
onions, pepper, beans, cassava), 10 fictional farmers and 10
fictional bulk buyers across 6 fictional areas (Greenvale,
Riverbend, Hillcrest, Sunnyfield, Lakeview, Meadowgate).

## Install

No dependencies — Python 3.10+ standard library only.

```bash
git clone https://github.com/CyberObiX/harvestlink.git
cd harvestlink
```

## Run

**Command line — the built-in example (Tomatoes matches):**

```bash
python cli.py --example
```

**Command line — matches, areas, people, prices:**

```bash
python cli.py --produce tomatoes
python cli.py --area Greenvale
python cli.py --farmer F01
python cli.py --buyer B01
python cli.py --price tomatoes 520
python cli.py --list-produces
python cli.py --list-areas
```

Add `--json` to `--example`, `--produce`, `--area` or `--price` to
get the result as JSON.

**Command line — interactive mode (no arguments):**

```bash
python cli.py
```

```text
harvestlink> produce tomatoes
harvestlink> area Greenvale
harvestlink> farmer F01
harvestlink> buyer B01
harvestlink> price tomatoes 520
harvestlink> list
harvestlink> quit
```

**Web UI:**

```bash
python app.py
# open http://127.0.0.1:8022
```

## Example

```bash
$ python cli.py --example

DEMO DATA — all farmers, buyers, areas and prices are fictional examples, not real people, places or market prices

Example: Tomatoes — farmer-to-buyer matches (best first)
Demo market price: ₦600/kg
----------------------------------------------------------------
#1 Score 97.7/100 — Tunde Balogun (Riverbend) -> FreshMart Foods Ltd (Riverbend)
    Tomatoes: 1,000 kg matched (farmer has 1,200 kg, buyer needs 1,000 kg)
    Asking ₦650/kg, offered ₦600/kg
    Farmer price: ₦650/kg vs market ₦600/kg — FAIR (+₦50/kg, +8.3%)
    Buyer price:  ₦600/kg vs market ₦600/kg — FAIR (₦0/kg, 0.0%)
    Transport: 0.0 km, about ₦0 (₦0/kg)
```

```bash
$ python cli.py --price tomatoes 520

DEMO DATA — all farmers, buyers, areas and prices are fictional examples, not real people, places or market prices

tomatoes: ₦520/kg vs market ₦600/kg — BELOW MARKET (-₦80/kg, -13.3%)
```

## How the match score works

Each farmer–buyer pair for the same produce scores 0–100:

- **Price fit (30 points):** the buyer's offered price covers the
  farmer's asking price in full, scaled down when it falls short.
- **Quantity fit (30 points):** how much of the buyer's need the
  farmer's available quantity covers.
- **Distance (40 points):** full marks in the same area, falling to
  zero at 500 km apart.

## Project structure

```
harvestlink/
├── checker.py             # matching engine (demo data, scores, prices, transport)
├── cli.py                 # command-line interface (example + interactive)
├── app.py                 # web UI (stdlib http.server, port 8022)
└── tests/
    └── test_checker.py
```

## Tests

```bash
python -m unittest discover -s tests -v
```

## What this cannot do

- **The data is demo/fictional, not live.** Every farmer, buyer,
  area and price was invented for demonstration. The prices are
  fictional examples, not real market prices — do not use them to
  set a selling price, negotiate a purchase, or plan a real trade.
- **There is no live data source.** Prices, quantities and harvest
  dates are a static file; nothing here reads a market, a farm, or
  any live feed.
- **It arranges no real buyers or transport.** No farmer or buyer
  in the dataset is a real person or company, no order is placed,
  no payment is taken, and no vehicle is booked. Transport costs
  are estimates from a demo rate, not quotes.
- **Distances are straight lines on a demo grid,** not road
  distances — real routes, road conditions and loading time are
  not modelled.
- **A high match score is not a deal.** It only says the produce,
  quantity, price and distance line up on demo figures; a real
  match still needs quality checks, payment terms and a confirmed
  delivery.

## License

MIT — see [LICENSE](LICENSE).
```

