"""Tests for harvestlink."""

import os
import sys

# Allow the suite to run from the portfolio root as well as from
# inside the harvestlink folder.
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import unittest

from checker import (
    DEMO_BUYERS,
    DEMO_FARMERS,
    DEMO_NOTICE,
    best_matches_for_buyer,
    best_matches_for_farmer,
    distance_km,
    fair_price,
    find_buyers,
    find_farmers,
    find_matches,
    get_buyer,
    get_farmer,
    list_areas,
    list_produces,
    market_price,
    match_score,
    transport_cost,
)


class TestDemoNotice(unittest.TestCase):
    def test_demo_notice_is_present(self):
        self.assertIn("DEMO DATA", DEMO_NOTICE)
        self.assertIn("fictional", DEMO_NOTICE.lower())


class TestListings(unittest.TestCase):
    def test_lists_are_sorted_and_unique(self):
        produces = list_produces()
        areas = list_areas()
        self.assertEqual(produces, sorted(set(produces)))
        self.assertEqual(areas, sorted(set(areas)))
        self.assertIn("Tomatoes", produces)
        self.assertIn("Greenvale", areas)

    def test_dataset_has_enough_farmers_buyers_and_prices(self):
        self.assertGreaterEqual(len(DEMO_FARMERS), 8)
        self.assertGreaterEqual(len(DEMO_BUYERS), 8)
        self.assertGreaterEqual(len(list_produces()), 8)

    def test_every_farmer_and_buyer_has_positive_quantity_and_price(self):
        for farmer in DEMO_FARMERS:
            self.assertGreater(farmer.quantity_kg, 0)
            self.assertGreater(farmer.asking_price_ngn_per_kg, 0)
            self.assertTrue(farmer.harvest_date)
        for buyer in DEMO_BUYERS:
            self.assertGreater(buyer.quantity_needed_kg, 0)
            self.assertGreater(buyer.offered_price_ngn_per_kg, 0)


class TestLookups(unittest.TestCase):
    def test_find_farmers_by_produce_is_case_insensitive(self):
        lower = find_farmers(produce="tomatoes")
        upper = find_farmers(produce="TOMATOES")
        self.assertEqual(lower, upper)
        self.assertGreaterEqual(len(lower), 2)

    def test_find_farmers_by_area(self):
        rows = find_farmers(area="Greenvale")
        self.assertTrue(all(f.area == "Greenvale" for f in rows))
        self.assertGreaterEqual(len(rows), 2)

    def test_find_buyers_by_produce_and_area(self):
        self.assertGreaterEqual(len(find_buyers(produce="Rice")), 2)
        self.assertEqual(find_buyers(area="Nowhere"), [])

    def test_get_farmer_and_buyer_by_id(self):
        self.assertEqual(get_farmer("F01").name, "Adaeze Okafor")
        self.assertEqual(get_buyer("B01").name, "FreshMart Foods Ltd")
        self.assertIsNone(get_farmer("F99"))
        self.assertIsNone(get_buyer("B99"))

    def test_market_price_lookup(self):
        price = market_price("tomatoes")
        self.assertIsNotNone(price)
        self.assertEqual(price.price_ngn_per_kg, 600)
        self.assertIsNone(market_price("pineapple"))


class TestFairPrice(unittest.TestCase):
    def test_fair_within_ten_percent(self):
        # Tomatoes market price is ₦600/kg; ₦580 is within 10%.
        check = fair_price("tomatoes", 580)
        self.assertEqual(check.verdict, "FAIR")
        self.assertEqual(check.gap_ngn_per_kg, -20)
        self.assertAlmostEqual(check.gap_percent, -3.3, places=1)

    def test_below_market(self):
        # ₦520/kg is 13.3% below the ₦600/kg demo market price.
        check = fair_price("tomatoes", 520)
        self.assertEqual(check.verdict, "BELOW MARKET")
        self.assertEqual(check.gap_ngn_per_kg, -80)
        self.assertAlmostEqual(check.gap_percent, -13.3, places=1)

    def test_above_market(self):
        # ₦700/kg is 16.7% above the ₦600/kg demo market price.
        check = fair_price("tomatoes", 700)
        self.assertEqual(check.verdict, "ABOVE MARKET")
        self.assertEqual(check.gap_ngn_per_kg, 100)
        self.assertAlmostEqual(check.gap_percent, 16.7, places=1)

    def test_boundary_is_fair(self):
        # Exactly 10% below the market price still counts as FAIR.
        check = fair_price("tomatoes", 540)
        self.assertEqual(check.verdict, "FAIR")

    def test_unknown_produce_is_none(self):
        self.assertIsNone(fair_price("pineapple", 500))

    def test_rejects_zero_or_negative_price(self):
        with self.assertRaises(ValueError):
            fair_price("tomatoes", 0)
        with self.assertRaises(ValueError):
            fair_price("tomatoes", -100)


class TestTransport(unittest.TestCase):
    def test_same_area_is_zero_distance(self):
        self.assertEqual(distance_km("Greenvale", "Greenvale"), 0.0)

    def test_distance_between_areas(self):
        # Greenvale (0, 0) to Riverbend (60, 40): sqrt(60^2 + 40^2).
        self.assertAlmostEqual(distance_km("Greenvale", "Riverbend"),
                               72.1, places=1)

    def test_unknown_area_is_none(self):
        self.assertIsNone(distance_km("Greenvale", "Nowhere"))
        self.assertIsNone(transport_cost("Nowhere", "Greenvale", 1000))

    def test_transport_cost_math(self):
        # 1000 kg over 72.1 km at ₦250 per tonne-km = ₦18,025.
        note = transport_cost("Greenvale", "Riverbend", 1000)
        self.assertIsNotNone(note)
        self.assertEqual(note.distance_km, 72.1)
        self.assertAlmostEqual(note.cost_ngn, 18025, places=0)
        self.assertAlmostEqual(note.cost_ngn_per_kg, 18.02, places=2)

    def test_transport_in_same_area_costs_nothing(self):
        note = transport_cost("Greenvale", "Greenvale", 500)
        self.assertEqual(note.cost_ngn, 0)

    def test_transport_rejects_zero_or_negative_quantity(self):
        with self.assertRaises(ValueError):
            transport_cost("Greenvale", "Riverbend", 0)
        with self.assertRaises(ValueError):
            transport_cost("Greenvale", "Riverbend", -50)


class TestMatching(unittest.TestCase):
    def test_matches_only_pair_same_produce(self):
        for match in find_matches():
            self.assertEqual(match.farmer.produce, match.buyer.produce)

    def test_matches_are_sorted_best_first(self):
        matches = find_matches("Tomatoes")
        scores = [m.score for m in matches]
        self.assertEqual(scores, sorted(scores, reverse=True))
        self.assertGreaterEqual(len(matches), 4)

    def test_match_score_is_zero_for_different_produce(self):
        farmer = get_farmer("F01")  # Tomatoes
        buyer = get_buyer("B02")    # Rice
        self.assertEqual(match_score(farmer, buyer), 0.0)

    def test_match_score_is_bounded(self):
        for match in find_matches():
            self.assertGreaterEqual(match.score, 0)
            self.assertLessEqual(match.score, 100)

    def test_top_tomato_match(self):
        # F02 (Riverbend, 1200 kg, ₦650) vs B01 (Riverbend, 1000 kg,
        # ₦600): price 27.7, quantity 30, same-area distance 40 -> 97.7.
        matches = find_matches("Tomatoes")
        top = matches[0]
        self.assertEqual(top.farmer.id, "F02")
        self.assertEqual(top.buyer.id, "B01")
        self.assertAlmostEqual(top.score, 97.7, places=1)
        self.assertEqual(top.quantity_matched_kg, 1000)

    def test_match_carries_price_checks_and_transport(self):
        top = find_matches("Tomatoes")[0]
        self.assertEqual(top.farmer_price_check.verdict, "FAIR")
        self.assertEqual(top.buyer_price_check.verdict, "FAIR")
        self.assertEqual(top.distance_km, 0.0)
        self.assertEqual(top.transport_cost_ngn, 0.0)

    def test_unknown_produce_has_no_matches(self):
        self.assertEqual(find_matches("pineapple"), [])


class TestBestMatches(unittest.TestCase):
    def test_best_matches_for_farmer(self):
        matches = best_matches_for_farmer("F01")
        self.assertLessEqual(len(matches), 3)
        self.assertTrue(all(m.farmer.id == "F01" for m in matches))
        scores = [m.score for m in matches]
        self.assertEqual(scores, sorted(scores, reverse=True))

    def test_best_matches_for_buyer(self):
        matches = best_matches_for_buyer("B01")
        self.assertLessEqual(len(matches), 3)
        self.assertTrue(all(m.buyer.id == "B01" for m in matches))

    def test_best_matches_unknown_id_is_empty(self):
        self.assertEqual(best_matches_for_farmer("F99"), [])
        self.assertEqual(best_matches_for_buyer("B99"), [])


if __name__ == "__main__":
    unittest.main()
