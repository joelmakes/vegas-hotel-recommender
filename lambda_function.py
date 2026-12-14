
import json
from recommender import HotelRecommender, PreferenceError

# Load our saved model and hotel catalog
recommender = HotelRecommender()


def lambda_handler(event, context):

    # Step 1: Only allow POST requests
    method = event.get("requestContext", {}).get("http", {}).get("method")

    if method != "POST":
        return {
            "statusCode": 405,
            "body": json.dumps({"error": "POST required"})
        }

    # Step 2: Read the user's preferences
    try:
        preferences = json.loads(event.get("body") or "{}")

        # Step 3: Run our existing recommender
        results = recommender.recommend(preferences)

        # Step 4: Return the recommendations
        return {
            "statusCode": 200,
            "body": json.dumps({
                "results": results,
                "count": len(results)
            })
        }

    except (json.JSONDecodeError, PreferenceError) as error:
        return {
            "statusCode": 400,
            "body": json.dumps({"error": str(error)})
        }
