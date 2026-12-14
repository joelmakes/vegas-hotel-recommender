"""Local recommendation engine for the CS446 Las Vegas hotel project.

Only load model files you trust: joblib uses Python pickle internally.
Run with the dependency versions used when the model was trained.
"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from typing import Any

import joblib
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent
AMENITIES = (
    "Pool", "Gym", "Tennis court", "Spa", "Casino", "Free internet"
)
TRAVELER_KEYS = {
    "user_continent": "User continent",
    "period_of_stay": "Period of stay",
    "traveler_type": "Traveler type",
}


class PreferenceError(ValueError):
    """A user-provided preference cannot be used for a recommendation."""


class HotelRecommender:
    """Filter the hotel catalog, predict scores, then return ranked hotels."""

    def __init__(self, directory: str | Path = BASE_DIR):
        directory = Path(directory)
        with (directory / "model_info.json").open(encoding="utf-8") as f:
            self.info = json.load(f)
        with (directory / "hotels.json").open(encoding="utf-8") as f:
            self.hotels = json.load(f)
        self.model = joblib.load(directory / "hotel_model.joblib")
        self.features = list(self.info["features"])

        model_features = list(getattr(self.model, "feature_names_in_", []))
        if model_features != self.features:
            raise RuntimeError("The saved model and model_info.json have different feature orders.")
        if not self.hotels:
            raise RuntimeError("The hotel catalog is empty.")
        for hotel in self.hotels:
            required_fields = {"Hotel name", "Hotel stars", *AMENITIES}
            if not required_fields.issubset(hotel):
                raise RuntimeError(f"Hotel has missing catalog fields: {hotel!r}")
            for amenity in AMENITIES:
                if hotel[amenity] not in ("YES", "NO"):
                    raise RuntimeError(f"Unexpected catalog value for {amenity}")

        # Read valid values from the encoder INSIDE the saved pipeline; this
        # prevents the website from submitting misspelled or unseen categories.
        preprocessor = self.model.named_steps["preprocessing"]
        categorical = preprocessor.named_transformers_["categorical"]
        categorical_columns = list(preprocessor.transformers_[0][2])
        self.valid_categories = {
            column: set(categories.tolist())
            for column, categories in zip(categorical_columns, categorical.categories_)
        }

    def _validate_preferences(self, preferences: dict[str, Any]) -> tuple[dict[str, str], float, list[str], list[str]]:
        if not isinstance(preferences, dict):
            raise PreferenceError("Preferences must be a JSON object.")

        traveler: dict[str, str] = {}
        for user_key, model_column in TRAVELER_KEYS.items():
            value = preferences.get(user_key)
            if not isinstance(value, str) or value not in self.valid_categories[model_column]:
                allowed = ", ".join(sorted(self.valid_categories[model_column]))
                raise PreferenceError(f"Invalid {user_key}. Choose one of: {allowed}.")
            traveler[model_column] = value

        min_stars = preferences.get("min_stars", 0)
        if (isinstance(min_stars, bool) or not isinstance(min_stars, (int, float))
                or not math.isfinite(min_stars) or not 0 <= min_stars <= 5):
            raise PreferenceError("min_stars must be a number between 0 and 5.")

        aliases = {a.casefold(): a for a in AMENITIES}

        def parse_amenities(key: str) -> list[str]:
            requested = preferences.get(key, [])
            if not isinstance(requested, list) or any(not isinstance(x, str) for x in requested):
                raise PreferenceError(f"{key} must be a list of amenity names.")
            selected: list[str] = []
            for name in requested:
                canonical = aliases.get(name.strip().casefold())
                if canonical is None:
                    raise PreferenceError(f"Unknown amenity: {name}. Options: {', '.join(AMENITIES)}.")
                if canonical not in selected:
                    selected.append(canonical)
            return selected

        required = parse_amenities("required_amenities")
        excluded = parse_amenities("excluded_amenities")
        if overlap := set(required).intersection(excluded):
            raise PreferenceError(f"Cannot require and exclude the same amenity: {', '.join(sorted(overlap))}.")
        return traveler, float(min_stars), required, excluded

    def recommend(self, preferences: dict[str, Any]) -> list[dict[str, Any]]:
        """Return up to three hotels ordered by descending predicted review score.

        An empty result means no hotels meet *all* required constraints.
        The model predicts review scores; it does not predict nightly prices.
        """
        traveler, min_stars, required_amenities, excluded_amenities = self._validate_preferences(preferences)
        eligible = [
            hotel for hotel in self.hotels
            if float(hotel["Hotel stars"]) >= min_stars
            and all(hotel[amenity] == "YES" for amenity in required_amenities)
            and all(hotel[amenity] == "NO" for amenity in excluded_amenities)
        ]
        if not eligible:
            return []

        inputs = [
            {
                **traveler,
                "Pool": hotel["Pool"],
                "Gym": hotel["Gym"],
                "Tennis court": hotel["Tennis court"],
                "Spa": hotel["Spa"],
                "Casino": hotel["Casino"],
                "Free internet": hotel["Free internet"],
                "Hotel stars": float(hotel["Hotel stars"]),
                "Hotel name": hotel["Hotel name"],
            }
            for hotel in eligible
        ]
        # The saved Pipeline performs its own OneHotEncoder transformations.
        # Column names and order must exactly match those used during training.
        frame = pd.DataFrame(inputs, columns=self.features)
        predictions = self.model.predict(frame)
        if len(predictions) != len(eligible):
            raise RuntimeError("Model returned an unexpected number of predictions.")

        results = []
        for hotel, prediction in zip(eligible, predictions):
            score = float(prediction)
            if not math.isfinite(score):
                raise RuntimeError("Model returned a non-finite predicted score.")
            results.append({
                "hotel_name": hotel["Hotel name"],
                "hotel_stars": float(hotel["Hotel stars"]),
                "predicted_score": round(score, 3),
                "amenities": {amenity: hotel[amenity] == "YES" for amenity in AMENITIES},
                "_full_score": score,
            })
        results.sort(key=lambda hotel: (-hotel["_full_score"], hotel["hotel_name"]))
        top_three = results[:3]
        for hotel in top_three:
            del hotel["_full_score"]
        return top_three


EXAMPLE_PREFERENCES = {
    "user_continent": "North America",
    "period_of_stay": "Dec-Feb",
    "traveler_type": "Couples",
    "min_stars": 4,
    "required_amenities": ["Pool", "Spa"],
}


def main() -> None:
    parser = argparse.ArgumentParser(description="Predict the top three matching Las Vegas hotels")
    parser.add_argument("--request", type=Path, help="Path to a JSON preferences file")
    args = parser.parse_args()
    preferences = EXAMPLE_PREFERENCES
    if args.request:
        with args.request.open(encoding="utf-8") as f:
            preferences = json.load(f)
    try:
        hotels = HotelRecommender().recommend(preferences)
    except PreferenceError as e:
        parser.error(str(e))
    print(json.dumps({"results": hotels, "count": len(hotels)}, indent=2))


if __name__ == "__main__":
    main()
