# Las Vegas Hotel Recommender — Local Backend (Step 1)

This is the **local recommendation engine**, not the AWS website or Lambda service.
It reuses the exported Random Forest pipeline; **no retraining** is needed.

## Files

- `recommender.py` — validate traveler preferences, filter by mandatory requirements, predict review scores and rank top 3.
- `hotel_model.joblib` — previously trained model, including categorical preprocessing.
- `hotels.json` — 21 historical hotel records.
- `model_info.json` — original Python/scikit-learn/NumPy versions and 11 ordered features.
- `example_request.json` — a test request (same shape intended for the future AWS endpoint).
- `tests/test_recommender.py` — local unit tests.

## Setup (run these commands on your laptop, not AWS CloudShell or Lambda)

Use **Python 3.13**, and install the versions in `requirements.txt`. The model was exported with Python 3.13.18, scikit-learn 1.6.1, and NumPy 2.4.6. Using a different scikit-learn version may prevent the model from loading or may change predictions.

```bash
cd vegas_hotel_recommender
python3.13 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python recommender.py --request example_request.json
python -m unittest discover -s tests -v
```

`python recommender.py` (without `--request`) runs the built-in example.

## Input schema

```json
{
  "user_continent": "North America",
  "period_of_stay": "Dec-Feb",
  "traveler_type": "Couples",
  "min_stars": 4,
  "required_amenities": ["Pool", "Spa"]
}
```

The first three values are **required** and must match the trained model's categories:

- `user_continent`: `Africa`, `Asia`, `Europe`, `North America`, `Oceania`, `South America`
- `period_of_stay`: `Dec-Feb`, `Mar-May`, `Jun-Aug`, `Sep-Nov`
- `traveler_type`: `Business`, `Couples`, `Families`, `Friends`, `Solo`

`min_stars`, `required_amenities`, and `excluded_amenities` are optional (defaults: `0`, `[]`, and `[]`). Add an `excluded_amenities` list, such as `["Casino"]`, to request hotels that **do not** have those amenities. An amenity cannot appear in both lists.
Allowed amenities are `Pool`, `Gym`, `Tennis court`, `Spa`, `Casino`, `Free internet`.

## Recommendation behavior

1. Filters hotel records using minimum star rating, **all** required amenities (`YES`), and **all** excluded amenities (`NO`).
2. Builds a named DataFrame containing the exact **11 input features** expected by the original model.
3. Calls the saved pipeline's `predict()` to generate predicted review scores.
4. Sorts by descending **unrounded** prediction and returns **up to three** hotels. If nothing qualifies, returns `[]`.

The `hotel_stars` output means the property's classification; `predicted_score` is the model's estimated **guest review score**. These are **not the same value**. The results should be presented as historical-data estimates, not verified live hotel recommendations. The catalog reflects historical data and may contain hotels that have closed, changed names, or changed amenities. No current rates, real-time availability, or prices are provided.

## Next (not implemented yet)

Connect `HotelRecommender.recommend()` to a Lambda handler, deploy with compatible dependencies, create an HTTPS endpoint, then build and host the frontend with S3/CloudFront. Do not deploy an unauthenticated public endpoint without considering request throttling, validation and cost controls.
