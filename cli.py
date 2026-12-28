"""Command-line interface for harvestlink.

Usage:
    python cli.py --example
    python cli.py --example --json
    python cli.py --produce tomatoes
    python cli.py --area Greenvale
    python cli.py --farmer F01
    python cli.py --buyer B01
    python cli.py --price tomatoes 520
    python cli.py --list-produces
    python cli.py --list-areas
    python cli.py                 # interactive mode

All farmers, buyers, areas and prices are DEMO DATA — fictional
entries, not real people, places or market prices.
"""

from __future__ import annotations

import argparse
import json
import sys

from checker import (
    DEMO_NOTICE,
    best_matches_for_buyer,
    best_matches_for_farmer,
    fair_price,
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


def _fmt(n: float) -> str:
    if n < 0:
        return f"-₦{-n:,.0f}"
    return f"₦{n:,.0f}"


def _print_demo_banner() -> None:
    print(f"\n{DEMO_NOTICE}\n")


def _price_line(check) -> str:
    if check is None:
        return "no demo market price"
    sign = "+" if check.gap_ngn_per_kg > 0 else ""
    return (
        f"{_fmt(check.price_ngn_per_kg)}/kg vs market "
        f"{_fmt(check.market_price_ngn_per_kg)}/kg — {check.verdict} "
        f"({sign}{_fmt(check.gap_ngn_per_kg)}/kg, "
        f"{sign}{check.gap_percent:.1f}%)"
    )


def _print_match(match, rank: int | None = None) -> None:
    prefix = f"#{rank} " if rank else ""
    farmer, buyer = match.farmer, match.buyer
    print(
        f"{prefix}Score {match.score:.1f}/100 — "
        f"{farmer.name} ({farmer.area}) -> {buyer.name} ({buyer.area})"
    )
    print(
        f"    {farmer.produce}: {match.quantity_matched_kg:,.0f} kg matched "
        f"(farmer has {farmer.quantity_kg:,.0f} kg, "
        f"buyer needs {buyer.quantity_needed_kg:,.0f} kg)"
    )
    print(
        f"    Asking {_fmt(farmer.asking_price_ngn_per_kg)}/kg, "
        f"offered {_fmt(buyer.offered_price_ngn_per_kg)}/kg"
    )
    print(f"    Farmer price: {_price_line(match.farmer_price_check)}")
    print(f"    Buyer price:  {_price_line(match.buyer_price_check)}")
    print(
        f"    Transport: {match.distance_km:.1f} km, "
        f"about {_fmt(match.transport_cost_ngn)} "
        f"({_fmt(match.transport_cost_ngn / match.quantity_matched_kg)}/kg)"
    )


def _match_dict(match) -> dict:
    def _check_dict(check):
        if check is None:
            return None
        return {
            "produce": check.produce,
            "price_ngn_per_kg": check.price_ngn_per_kg,
            "market_price_ngn_per_kg": check.market_price_ngn_per_kg,
            "verdict": check.verdict,
            "gap_ngn_per_kg": check.gap_ngn_per_kg,
            "gap_percent": check.gap_percent,
        }

    return {
        "farmer": {
            "id": match.farmer.id,
            "name": match.farmer.name,
            "area": match.farmer.area,
            "produce": match.farmer.produce,
            "quantity_kg": match.farmer.quantity_kg,
            "harvest_date": match.farmer.harvest_date,
            "asking_price_ngn_per_kg":
                match.farmer.asking_price_ngn_per_kg,
        },
        "buyer": {
            "id": match.buyer.id,
            "name": match.buyer.name,
            "area": match.buyer.area,
            "produce": match.buyer.produce,
            "quantity_needed_kg": match.buyer.quantity_needed_kg,
            "offered_price_ngn_per_kg":
                match.buyer.offered_price_ngn_per_kg,
        },
        "score": match.score,
        "quantity_matched_kg": match.quantity_matched_kg,
        "distance_km": match.distance_km,
        "transport_cost_ngn": match.transport_cost_ngn,
        "farmer_price_check": _check_dict(match.farmer_price_check),
        "buyer_price_check": _check_dict(match.buyer_price_check),
    }


def _example(quiet: bool = False) -> dict:
    """The built-in example: matches for demo Tomatoes."""
    produce = "Tomatoes"
    matches = find_matches(produce)
    market = market_price(produce)
    if not quiet:
        print(f"Example: {produce} — farmer-to-buyer matches (best first)")
        print(f"Demo market price: {_fmt(market.price_ngn_per_kg)}/kg")
        print("-" * 64)
        for rank, match in enumerate(matches, start=1):
            _print_match(match, rank=rank)
            print()
    return {
        "produce": produce,
        "market_price_ngn_per_kg": market.price_ngn_per_kg,
        "matches": [_match_dict(m) for m in matches],
    }


def _print_farmer(farmer) -> None:
    check = fair_price(farmer.produce, farmer.asking_price_ngn_per_kg)
    print(f"{farmer.id} — {farmer.name} ({farmer.area})")
    print(
        f"  {farmer.produce}: {farmer.quantity_kg:,.0f} kg available, "
        f"harvest {farmer.harvest_date}"
    )
    print(
        f"  Asking {_fmt(farmer.asking_price_ngn_per_kg)}/kg — "
        f"{_price_line(check)}"
    )


def _print_buyer(buyer) -> None:
    check = fair_price(buyer.produce, buyer.offered_price_ngn_per_kg)
    print(f"{buyer.id} — {buyer.name} ({buyer.area})")
    print(
        f"  Wants {buyer.produce}: {buyer.quantity_needed_kg:,.0f} kg, "
        f"offering {_fmt(buyer.offered_price_ngn_per_kg)}/kg"
    )
    print(f"  Offered price: {_price_line(check)}")


def _interactive() -> int:
    print("HarvestLink — interactive mode (DEMO data)")
    print("Commands: produce <name> | area <name> | farmer <id> | "
          "buyer <id> | price <produce> <naira/kg> | list | quit")
    while True:
        try:
            raw = input("\nharvestlink> ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye.")
            return 0
        if not raw:
            continue
        parts = raw.split()
        command = parts[0].lower()
        if command in ("quit", "exit", "q"):
            print("Goodbye.")
            return 0
        if command == "list":
            print("Produces: " + ", ".join(list_produces()))
            print("Areas: " + ", ".join(list_areas()))
            print("Farmers: " + ", ".join(
                f"{f.id} {f.name}" for f in find_farmers()))
            print("Buyers: " + ", ".join(
                f"{b.id} {b.name}" for b in find_buyers()))
            continue
        if command == "produce" and len(parts) >= 2:
            produce = " ".join(parts[1:])
            matches = find_matches(produce)
            if not matches:
                print(f"No matches for '{produce}'. Try 'list' to see "
                      "the produces in the demo data.")
                continue
            print(f"Matches for {produce} (best first):")
            for rank, match in enumerate(matches, start=1):
                _print_match(match, rank=rank)
                print()
            continue
        if command == "area" and len(parts) >= 2:
            area = " ".join(parts[1:])
            farmers = find_farmers(area=area)
            buyers = find_buyers(area=area)
            if not farmers and not buyers:
                print(f"Nothing in area '{area}'. Try 'list' to see "
                      "the areas in the demo data.")
                continue
            print(f"Farmers in {area}:")
            for farmer in farmers:
                _print_farmer(farmer)
            print(f"Buyers in {area}:")
            for buyer in buyers:
                _print_buyer(buyer)
            continue
        if command == "farmer" and len(parts) >= 2:
            farmer = get_farmer(parts[1])
            if farmer is None:
                print(f"No farmer with id '{parts[1]}'.")
                continue
            _print_farmer(farmer)
            print("Best buyers for this farmer:")
            for rank, match in enumerate(
                    best_matches_for_farmer(farmer.id), start=1):
                _print_match(match, rank=rank)
            continue
        if command == "buyer" and len(parts) >= 2:
            buyer = get_buyer(parts[1])
            if buyer is None:
                print(f"No buyer with id '{parts[1]}'.")
                continue
            _print_buyer(buyer)
            print("Best farmers for this buyer:")
            for rank, match in enumerate(
                    best_matches_for_buyer(buyer.id), start=1):
                _print_match(match, rank=rank)
            continue
        if command == "price" and len(parts) >= 3:
            try:
                price = float(parts[-1])
            except ValueError:
                print("Price must be a number, in naira per kg.")
                continue
            produce = " ".join(parts[1:-1])
            try:
                check = fair_price(produce, price)
            except ValueError as exc:
                print(f"Error: {exc}")
                continue
            if check is None:
                print(f"No demo market price for '{produce}'.")
                continue
            print(f"{produce}: {_price_line(check)}")
            continue
        print("Unknown command. Try: produce, area, farmer, buyer, "
              "price, list, quit")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Match demo farmers to demo bulk buyers.")
    parser.add_argument("--produce",
                        help="Show matches for a produce, best first")
    parser.add_argument("--area",
                        help="Show demo farmers and buyers in an area")
    parser.add_argument("--farmer",
                        help="Show a demo farmer and their best buyers")
    parser.add_argument("--buyer",
                        help="Show a demo buyer and their best farmers")
    parser.add_argument("--price", nargs=2, metavar=("PRODUCE", "NGN_PER_KG"),
                        help="Check a price against the demo market price")
    parser.add_argument("--list-produces", action="store_true",
                        help="List all produces in the demo data")
    parser.add_argument("--list-areas", action="store_true",
                        help="List all demo areas")
    parser.add_argument("--example", action="store_true",
                        help="Run the built-in example (Tomatoes matches)")
    parser.add_argument("--json", action="store_true",
                        help="Print the result as JSON")
    args = parser.parse_args(argv)

    if not args.json:
        _print_demo_banner()

    if args.example:
        result = _example(quiet=args.json)
        if args.json:
            print(json.dumps({"demo": DEMO_NOTICE, **result}, indent=2))
        return 0

    if args.list_produces:
        produces = list_produces()
        if args.json:
            print(json.dumps({"demo": DEMO_NOTICE, "produces": produces},
                             indent=2))
        else:
            print("Produces in the demo data:")
            for produce in produces:
                print(f"  - {produce}")
        return 0

    if args.list_areas:
        areas = list_areas()
        if args.json:
            print(json.dumps({"demo": DEMO_NOTICE, "areas": areas},
                             indent=2))
        else:
            print("Demo areas:")
            for area in areas:
                print(f"  - {area}")
        return 0

    if args.produce:
        matches = find_matches(args.produce)
        if not matches:
            print(f"No matches for produce '{args.produce}'.")
            print("Try --list-produces to see the produces in the "
                  "demo data.")
            return 1
        if args.json:
            print(json.dumps(
                {"demo": DEMO_NOTICE,
                 "matches": [_match_dict(m) for m in matches]}, indent=2))
        else:
            print(f"Matches for {matches[0].farmer.produce} "
                  "(best first):")
            for rank, match in enumerate(matches, start=1):
                _print_match(match, rank=rank)
                print()
        return 0

    if args.area:
        farmers = find_farmers(area=args.area)
        buyers = find_buyers(area=args.area)
        if not farmers and not buyers:
            print(f"Nothing in area '{args.area}'.")
            print("Try --list-areas to see the areas in the demo data.")
            return 1
        if args.json:
            print(json.dumps({
                "demo": DEMO_NOTICE,
                "area": args.area,
                "farmers": [f.name for f in farmers],
                "buyers": [b.name for b in buyers],
            }, indent=2))
        else:
            print(f"Farmers in {args.area}:")
            for farmer in farmers:
                _print_farmer(farmer)
            print(f"Buyers in {args.area}:")
            for buyer in buyers:
                _print_buyer(buyer)
        return 0

    if args.farmer:
        farmer = get_farmer(args.farmer)
        if farmer is None:
            print(f"No farmer with id '{args.farmer}'.")
            return 1
        _print_farmer(farmer)
        print("Best buyers for this farmer:")
        for rank, match in enumerate(
                best_matches_for_farmer(farmer.id), start=1):
            _print_match(match, rank=rank)
        return 0

    if args.buyer:
        buyer = get_buyer(args.buyer)
        if buyer is None:
            print(f"No buyer with id '{args.buyer}'.")
            return 1
        _print_buyer(buyer)
        print("Best farmers for this buyer:")
        for rank, match in enumerate(
                best_matches_for_buyer(buyer.id), start=1):
            _print_match(match, rank=rank)
        return 0

    if args.price:
        produce, raw_price = args.price
        try:
            price = float(raw_price)
        except ValueError:
            print("Price must be a number, in naira per kg.")
            return 1
        try:
            check = fair_price(produce, price)
        except ValueError as exc:
            print(f"Error: {exc}")
            return 1
        if check is None:
            print(f"No demo market price for '{produce}'.")
            return 1
        if args.json:
            print(json.dumps({"demo": DEMO_NOTICE, "price_check": {
                "produce": check.produce,
                "price_ngn_per_kg": check.price_ngn_per_kg,
                "market_price_ngn_per_kg": check.market_price_ngn_per_kg,
                "verdict": check.verdict,
                "gap_ngn_per_kg": check.gap_ngn_per_kg,
                "gap_percent": check.gap_percent,
            }}, indent=2))
        else:
            print(f"{produce}: {_price_line(check)}")
        return 0

    if len(sys.argv) == 1 and argv is None:
        return _interactive()

    parser.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
