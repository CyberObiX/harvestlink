"""harvestlink — core farmer-to-buyer matching engine.

Direct farmer-to-bulk-buyer matching with transport notes and
fair-price guidance. Every farmer, buyer, area, price and distance
in this project is DEMO DATA — fictional entries invented for
demonstration. No real person, company, market or organisation is
named, and nothing here arranges a real buyer or real transport.

Features:
    - match farmers to buyers by produce + area + quantity
    - a match score / rank per pair (0–100)
    - fair-price guidance: compare an asking or offered price with
      the demo market price and flag BELOW MARKET / FAIR /
      ABOVE MARKET, with the gap in naira and percent
    - a transport note: distance between demo areas and an
      estimated transport cost from demo rates

All lookups are case-insensitive and run locally on the bundled
demo data.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

DEMO_NOTICE = (
    "DEMO DATA — all farmers, buyers, areas and prices are fictional "
    "examples, not real people, places or market prices"
)

# Demo transport rate: naira per tonne per kilometre.
DEMO_TRANSPORT_RATE_PER_TONNE_KM = 250.0

# A price within this fraction of the demo market price counts as FAIR.
FAIR_PRICE_TOLERANCE = 0.10


# ---------------------------------------------------------------------------
# Demo data
# ---------------------------------------------------------------------------


@dataclass
class Area:
    """A fictional demo area, placed on a simple x/y grid in km."""

    name: str
    x_km: float
    y_km: float


DEMO_AREAS: list[Area] = [
    Area("Greenvale", 0, 0),
    Area("Riverbend", 60, 40),
    Area("Hillcrest", 120, 20),
    Area("Sunnyfield", 40, 110),
    Area("Lakeview", 150, 90),
    Area("Meadowgate", 200, 30),
]


@dataclass
class Farmer:
    """A fictional DEMO farmer with produce to sell."""

    id: str
    name: str
    area: str
    produce: str
    quantity_kg: float
    harvest_date: str
    asking_price_ngn_per_kg: float


DEMO_FARMERS: list[Farmer] = [
    Farmer("F01", "Adaeze Okafor", "Greenvale", "Tomatoes", 800,
           "2026-12-30", 520),
    Farmer("F02", "Tunde Balogun", "Riverbend", "Tomatoes", 1200,
           "2026-12-29", 650),
    Farmer("F03", "Ngozi Eze", "Hillcrest", "Rice", 5000,
           "2027-01-05", 1700),
    Farmer("F04", "Ibrahim Musa", "Sunnyfield", "Maize", 3000,
           "2027-01-02", 480),
    Farmer("F05", "Funke Adeyemi", "Lakeview", "Yam", 1500,
           "2026-12-31", 900),
    Farmer("F06", "Chinedu Nwosu", "Meadowgate", "Onions", 2000,
           "2027-01-03", 750),
    Farmer("F07", "Aisha Bello", "Greenvale", "Pepper", 600,
           "2026-12-28", 1100),
    Farmer("F08", "Emeka Obi", "Riverbend", "Beans", 2500,
           "2027-01-04", 950),
    Farmer("F09", "Hauwa Sani", "Sunnyfield", "Cassava", 4000,
           "2027-01-06", 300),
    Farmer("F10", "Segun Alabi", "Hillcrest", "Tomatoes", 900,
           "2026-12-30", 580),
]


@dataclass
class Buyer:
    """A fictional DEMO bulk buyer looking for produce."""

    id: str
    name: str
    area: str
    produce: str
    quantity_needed_kg: float
    offered_price_ngn_per_kg: float


DEMO_BUYERS: list[Buyer] = [
    Buyer("B01", "FreshMart Foods Ltd", "Riverbend", "Tomatoes", 1000, 600),
    Buyer("B02", "Golden Grain Traders", "Hillcrest", "Rice", 4000, 1800),
    Buyer("B03", "Sunrise Agro Supplies", "Greenvale", "Maize", 2500, 500),
    Buyer("B04", "City Fresh Markets", "Lakeview", "Yam", 1200, 850),
    Buyer("B05", "NorthStar Produce Co", "Meadowgate", "Onions", 1800, 800),
    Buyer("B06", "Delta Foods Wholesale", "Sunnyfield", "Pepper", 500, 1000),
    Buyer("B07", "Harvest Hub Stores", "Greenvale", "Beans", 2000, 900),
    Buyer("B08", "River Valley Foods", "Hillcrest", "Tomatoes", 1500, 560),
    Buyer("B09", "Prime Agro Buyers", "Lakeview", "Cassava", 3500, 320),
    Buyer("B10", "FreshBasket Nigeria", "Riverbend", "Rice", 3000, 1650),
]


@dataclass
class MarketPrice:
    """A fictional DEMO fair-price reference for one produce."""

    produce: str
    price_ngn_per_kg: float


DEMO_MARKET_PRICES: list[MarketPrice] = [
    MarketPrice("Tomatoes", 600),
    MarketPrice("Rice", 1750),
    MarketPrice("Maize", 500),
    MarketPrice("Yam", 880),
    MarketPrice("Onions", 780),
    MarketPrice("Pepper", 1050),
    MarketPrice("Beans", 920),
    MarketPrice("Cassava", 310),
]


# ---------------------------------------------------------------------------
# Lookups
# ---------------------------------------------------------------------------


def _norm(text: str) -> str:
    return str(text or "").strip().lower()


def list_produces() -> list[str]:
    """All produces in the demo data, alphabetically, each listed once."""
    produces = {f.produce for f in DEMO_FARMERS}
    produces |= {b.produce for b in DEMO_BUYERS}
    produces |= {m.produce for m in DEMO_MARKET_PRICES}
    return sorted(produces)


def list_areas() -> list[str]:
    """All demo areas, alphabetically, each listed once."""
    return sorted(a.name for a in DEMO_AREAS)


def find_farmers(
    produce: str | None = None, area: str | None = None
) -> list[Farmer]:
    """Demo farmers, optionally filtered by produce and/or area."""
    rows = list(DEMO_FARMERS)
    if produce:
        rows = [f for f in rows if _norm(f.produce) == _norm(produce)]
    if area:
        rows = [f for f in rows if _norm(f.area) == _norm(area)]
    return sorted(rows, key=lambda f: f.name)


def find_buyers(
    produce: str | None = None, area: str | None = None
) -> list[Buyer]:
    """Demo buyers, optionally filtered by produce and/or area."""
    rows = list(DEMO_BUYERS)
    if produce:
        rows = [b for b in rows if _norm(b.produce) == _norm(produce)]
    if area:
        rows = [b for b in rows if _norm(b.area) == _norm(area)]
    return sorted(rows, key=lambda b: b.name)


def get_farmer(farmer_id: str) -> Farmer | None:
    """One demo farmer by id (e.g. "F01"), or None if unknown."""
    wanted = _norm(farmer_id)
    for farmer in DEMO_FARMERS:
        if _norm(farmer.id) == wanted:
            return farmer
    return None


def get_buyer(buyer_id: str) -> Buyer | None:
    """One demo buyer by id (e.g. "B01"), or None if unknown."""
    wanted = _norm(buyer_id)
    for buyer in DEMO_BUYERS:
        if _norm(buyer.id) == wanted:
            return buyer
    return None


def market_price(produce: str) -> MarketPrice | None:
    """The demo market price for a produce, or None if unknown."""
    wanted = _norm(produce)
    for entry in DEMO_MARKET_PRICES:
        if _norm(entry.produce) == wanted:
            return entry
    return None


# ---------------------------------------------------------------------------
# Fair-price guidance
# ---------------------------------------------------------------------------


@dataclass
class PriceCheck:
    """How one price compares with the demo market price."""

    produce: str
    price_ngn_per_kg: float
    market_price_ngn_per_kg: float
    verdict: str  # BELOW MARKET | FAIR | ABOVE MARKET
    gap_ngn_per_kg: float  # price minus market price
    gap_percent: float  # gap as a percentage of the market price


def fair_price(produce: str, price_ngn_per_kg: float) -> PriceCheck | None:
    """Compare ``price_ngn_per_kg`` with the demo market price.

    Within +/-10% of the market price counts as FAIR; further below
    is BELOW MARKET and further above is ABOVE MARKET. Returns None
    when the produce has no demo market price. Raises ValueError
    when the price is zero or negative.
    """
    entry = market_price(produce)
    if entry is None:
        return None
    price = float(price_ngn_per_kg)
    if price <= 0:
        raise ValueError("Price must be greater than zero.")
    gap = price - entry.price_ngn_per_kg
    gap_percent = round(gap / entry.price_ngn_per_kg * 100, 1)
    if abs(gap) <= FAIR_PRICE_TOLERANCE * entry.price_ngn_per_kg:
        verdict = "FAIR"
    elif gap < 0:
        verdict = "BELOW MARKET"
    else:
        verdict = "ABOVE MARKET"
    return PriceCheck(
        produce=entry.produce,
        price_ngn_per_kg=price,
        market_price_ngn_per_kg=entry.price_ngn_per_kg,
        verdict=verdict,
        gap_ngn_per_kg=gap,
        gap_percent=gap_percent,
    )


# ---------------------------------------------------------------------------
# Transport
# ---------------------------------------------------------------------------


def _area(name: str) -> Area | None:
    wanted = _norm(name)
    for area in DEMO_AREAS:
        if _norm(area.name) == wanted:
            return area
    return None


def distance_km(area_a: str, area_b: str) -> float | None:
    """Straight-line distance in km between two demo areas.

    Returns 0.0 for the same area, and None when either area is
    unknown.
    """
    first = _area(area_a)
    second = _area(area_b)
    if first is None or second is None:
        return None
    return round(
        math.hypot(first.x_km - second.x_km, first.y_km - second.y_km), 1
    )


@dataclass
class TransportNote:
    """Distance and estimated transport cost between two demo areas."""

    from_area: str
    to_area: str
    distance_km: float
    quantity_kg: float
    cost_ngn: float
    cost_ngn_per_kg: float


def transport_cost(
    area_a: str, area_b: str, quantity_kg: float
) -> TransportNote | None:
    """Estimate the transport cost for moving ``quantity_kg`` produce
    from ``area_a`` to ``area_b`` at the demo rate.

    Returns None when either area is unknown. Raises ValueError
    when the quantity is zero or negative.
    """
    distance = distance_km(area_a, area_b)
    if distance is None:
        return None
    quantity = float(quantity_kg)
    if quantity <= 0:
        raise ValueError("Quantity must be greater than zero.")
    tonnes = quantity / 1000
    cost = round(distance * DEMO_TRANSPORT_RATE_PER_TONNE_KM * tonnes, 0)
    return TransportNote(
        from_area=_area(area_a).name,
        to_area=_area(area_b).name,
        distance_km=distance,
        quantity_kg=quantity,
        cost_ngn=cost,
        cost_ngn_per_kg=round(cost / quantity, 2) if quantity else 0,
    )


# ---------------------------------------------------------------------------
# Matching
# ---------------------------------------------------------------------------


@dataclass
class Match:
    """One farmer–buyer pair for the same produce, ranked by score."""

    farmer: Farmer
    buyer: Buyer
    score: float  # 0–100
    quantity_matched_kg: float
    distance_km: float
    transport_cost_ngn: float
    farmer_price_check: PriceCheck | None
    buyer_price_check: PriceCheck | None


def match_score(farmer: Farmer, buyer: Buyer) -> float:
    """Score a farmer–buyer pair from 0 to 100.

    Only pairs for the same produce can match (other pairs score 0).
    The score is built from three parts:
      - price fit (30): the buyer's offered price covers the
        farmer's asking price, scaled down when it falls short;
      - quantity fit (30): how much of the buyer's need the
        farmer's available quantity covers;
      - distance (40): full marks in the same area, falling to
        zero at 500 km apart.
    """
    if _norm(farmer.produce) != _norm(buyer.produce):
        return 0.0
    price_part = 30 * min(buyer.offered_price_ngn_per_kg
                          / farmer.asking_price_ngn_per_kg, 1.0)
    quantity_part = 30 * min(farmer.quantity_kg
                             / buyer.quantity_needed_kg, 1.0)
    distance = distance_km(farmer.area, buyer.area)
    distance_part = 40 * max(0.0, 1 - (distance or 0) / 500)
    return round(price_part + quantity_part + distance_part, 1)


def find_matches(produce: str | None = None) -> list[Match]:
    """All farmer–buyer pairs for the same produce, best score first.

    When ``produce`` is given, only pairs for that produce are
    returned. Each match carries the matched quantity (the smaller
    of what the farmer has and what the buyer needs), the distance
    and transport cost, and both sides' fair-price verdicts.
    """
    farmers = find_farmers(produce=produce) if produce else DEMO_FARMERS
    buyers = find_buyers(produce=produce) if produce else DEMO_BUYERS
    matches: list[Match] = []
    for farmer in farmers:
        for buyer in buyers:
            if _norm(farmer.produce) != _norm(buyer.produce):
                continue
            quantity = min(farmer.quantity_kg, buyer.quantity_needed_kg)
            note = transport_cost(farmer.area, buyer.area, quantity)
            matches.append(Match(
                farmer=farmer,
                buyer=buyer,
                score=match_score(farmer, buyer),
                quantity_matched_kg=quantity,
                distance_km=note.distance_km if note else 0.0,
                transport_cost_ngn=note.cost_ngn if note else 0.0,
                farmer_price_check=fair_price(
                    farmer.produce, farmer.asking_price_ngn_per_kg),
                buyer_price_check=fair_price(
                    buyer.produce, buyer.offered_price_ngn_per_kg),
            ))
    return sorted(matches, key=lambda m: m.score, reverse=True)


def best_matches_for_farmer(farmer_id: str, limit: int = 3) -> list[Match]:
    """The top ``limit`` buyers for one demo farmer, best score first."""
    farmer = get_farmer(farmer_id)
    if farmer is None:
        return []
    return [m for m in find_matches(farmer.produce)
            if m.farmer.id == farmer.id][:limit]


def best_matches_for_buyer(buyer_id: str, limit: int = 3) -> list[Match]:
    """The top ``limit`` farmers for one demo buyer, best score first."""
    buyer = get_buyer(buyer_id)
    if buyer is None:
        return []
    return [m for m in find_matches(buyer.produce)
            if m.buyer.id == buyer.id][:limit]
