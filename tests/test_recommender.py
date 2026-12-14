"""Run from the project root: python -m unittest discover -s tests -v"""
import unittest

from recommender import HotelRecommender, PreferenceError, EXAMPLE_PREFERENCES


class RecommendationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.recommender = HotelRecommender()

    def test_catalog_and_model_agree(self):
        self.assertEqual(len(self.recommender.hotels), 21)
        self.assertEqual(len(self.recommender.features), 11)
        self.assertEqual(len({h["Hotel name"] for h in self.recommender.hotels}), 21)

    def test_returns_three_hotels_ranked_by_prediction(self):
        result = self.recommender.recommend(EXAMPLE_PREFERENCES)
        self.assertEqual(len(result), 3)
        scores = [hotel["predicted_score"] for hotel in result]
        self.assertEqual(scores, sorted(scores, reverse=True))

    def test_traveler_profile_affects_predicted_scores(self):
        couples = self.recommender.recommend(EXAMPLE_PREFERENCES)
        solo = self.recommender.recommend({**EXAMPLE_PREFERENCES, "traveler_type": "Solo"})
        couples_scores = {h["hotel_name"]: h["predicted_score"] for h in couples}
        solo_scores = {h["hotel_name"]: h["predicted_score"] for h in solo}
        common = couples_scores.keys() & solo_scores.keys()
        self.assertTrue(common)
        self.assertTrue(any(couples_scores[name] != solo_scores[name] for name in common))

    def test_required_amenities_and_stars_are_respected(self):
        result = self.recommender.recommend(EXAMPLE_PREFERENCES)
        self.assertTrue(all(h["hotel_stars"] >= 4 for h in result))
        self.assertTrue(all(h["amenities"]["Pool"] and h["amenities"]["Spa"] for h in result))

    def test_tennis_and_five_stars_returns_only_matching_hotels(self):
        prefs = {**EXAMPLE_PREFERENCES, "min_stars": 5, "required_amenities": ["Tennis court"]}
        result = self.recommender.recommend(prefs)
        self.assertTrue(0 < len(result) <= 3)
        self.assertTrue(all(h["amenities"]["Tennis court"] for h in result))
        self.assertTrue(all(h["hotel_stars"] >= 5 for h in result))

    def test_all_amenities_only_wynn(self):
        prefs = {**EXAMPLE_PREFERENCES, "min_stars": 5, "required_amenities": ["Tennis court", "Free internet", "Gym", "Spa", "Casino"]}
        result = self.recommender.recommend(prefs)
        self.assertEqual([x["hotel_name"] for x in result], ["Wynn Las Vegas"])

    def test_no_matches_with_five_stars_and_no_casino(self):
        prefs = {**EXAMPLE_PREFERENCES, "min_stars": 5, "required_amenities": [], "excluded_amenities": ["Casino"]}
        self.assertEqual(self.recommender.recommend(prefs), [])

    def test_excluded_amenities_are_respected(self):
        prefs = {**EXAMPLE_PREFERENCES, "min_stars": 3, "required_amenities": [], "excluded_amenities": ["Casino"]}
        result = self.recommender.recommend(prefs)
        self.assertTrue(len(result) > 0)
        self.assertTrue(all(not h["amenities"]["Casino"] for h in result))

    def test_conflicting_amenities_rejected(self):
        prefs = {**EXAMPLE_PREFERENCES, "required_amenities": ["Casino"], "excluded_amenities": ["Casino"]}
        with self.assertRaises(PreferenceError):
            self.recommender.recommend(prefs)

    def test_bad_continent_rejected(self):
        prefs = {**EXAMPLE_PREFERENCES, "user_continent": "Atlantis"}
        with self.assertRaises(PreferenceError):
            self.recommender.recommend(prefs)

    def test_wrong_stay_period_rejected(self):
        prefs = {**EXAMPLE_PREFERENCES, "period_of_stay": "Jan-Mar"}
        with self.assertRaises(PreferenceError):
            self.recommender.recommend(prefs)

    def test_bad_amenity_rejected(self):
        prefs = {**EXAMPLE_PREFERENCES, "required_amenities": ["Airport Shuttle"]}
        with self.assertRaises(PreferenceError):
            self.recommender.recommend(prefs)

    def test_bool_min_stars_rejected(self):
        prefs = {**EXAMPLE_PREFERENCES, "min_stars": True}
        with self.assertRaises(PreferenceError):
            self.recommender.recommend(prefs)


if __name__ == "__main__":
    unittest.main()
