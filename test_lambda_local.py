
import json
from lambda_function import lambda_handler
from recommender import EXAMPLE_PREFERENCES

# Simulate a website sending an HTTP request
event = {
    "requestContext": {
        "http": {
            "method": "POST"
        }
    },
    "body": json.dumps(EXAMPLE_PREFERENCES)
}

# Simulate AWS invoking the handler
response = lambda_handler(event, None)

print("HTTP Status:", response["statusCode"])
print(json.dumps(json.loads(response["body"]), indent=2))