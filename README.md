# Las Vegas Hotel Recommender

A personalized Las Vegas hotel recommendation website developed for **CS 446 — Cloud Computing**.

This project uses a trained Random Forest machine learning model to recommend the top three Las Vegas hotels based on user preferences. The application is deployed using Amazon Web Services (AWS), Docker, and a JavaScript frontend.

**GitHub Repository:** https://github.com/joelmakes/vegas-hotel-recommender

## 1. Project Overview

Users enter their travel preferences, including:

- Continent of origin
- Period of stay
- Traveler type
- Minimum hotel star rating
- Required hotel amenities

The application processes these preferences using a Random Forest model trained on historical hotel review data. It returns up to three hotels, displaying their names, predicted review scores, star ratings, and available amenities.

The hotel dataset contains 21 historical properties. Recommendations are estimates based on historical information, not live booking availability.

## 2. System Architecture

The application uses the following AWS services:

| AWS Service        | Purpose                                                       |
| ------------------ | ------------------------------------------------------------- |
| Amazon S3          | Stores the HTML, CSS, and JavaScript frontend files           |
| Amazon CloudFront  | Securely delivers the website using HTTPS                     |
| Amazon API Gateway | Receives user requests through the `POST /recommend` endpoint |
| AWS Lambda         | Executes the Random Forest recommendation code                |
| Amazon ECR         | Stores the Docker container image used by Lambda              |
| Amazon CloudWatch  | Provides execution logs and monitoring                        |
| AWS IAM            | Controls AWS service permissions                              |
| AWS Budgets        | Monitors spending and provides cost alerts                    |

### Request and Response Flow

1. A user opens the website through Amazon CloudFront.
2. CloudFront delivers the frontend files stored in a private S3 bucket.
3. The user selects hotel preferences and clicks **Find My Hotels**.
4. JavaScript sends the preferences as JSON to Amazon API Gateway.
5. API Gateway invokes the AWS Lambda function.
6. Lambda executes the trained Random Forest model packaged in a Docker container image.
7. The model filters and ranks hotels based on the user's preferences.
8. Lambda returns the hotel recommendations as JSON through API Gateway.
9. JavaScript displays the returned hotel recommendations on the website.

## 3. Project Files

| File or Directory      | Description                                            |
| ---------------------- | ------------------------------------------------------ |
| `frontend/`            | HTML, CSS, and JavaScript website files                |
| `recommender.py`       | Hotel filtering, prediction, and ranking logic         |
| `lambda_function.py`   | AWS Lambda request handler                             |
| `hotel_model.joblib`   | Trained Random Forest model and preprocessing pipeline |
| `hotels.json`          | Historical hotel dataset containing 21 hotels          |
| `model_info.json`      | Model metadata and feature information                 |
| `Dockerfile`           | Container image configuration for AWS Lambda           |
| `requirements.txt`     | Python dependencies                                    |
| `example_request.json` | Example recommendation request                         |
| `tests/`               | Python unit tests                                      |
| `experiment_results/`  | Raw CSV files from the Lambda memory experiment        |

## 4. Local Setup

### Requirements

- Python 3.13
- pip
- Git
- Docker, for container testing and deployment
- AWS CLI, for AWS deployment

The trained model was originally exported using Python 3.13.18, scikit-learn 1.6.1, and NumPy 2.4.6. Compatible dependencies are specified in `requirements.txt`.

### Installation

Clone the repository:

```bash
git clone https://github.com/joelmakes/vegas-hotel-recommender.git
cd vegas-hotel-recommender
```

Create and activate a Python virtual environment:

```bash
python3.13 -m venv .venv
source .venv/bin/activate
```

Install dependencies:

```bash
python -m pip install -r requirements.txt
```

### Run the Recommendation Model

```bash
python recommender.py --request example_request.json
```

To run the built-in example:

```bash
python recommender.py
```

### Run Unit Tests

```bash
python -m unittest discover -s tests -v
```

### Run the Frontend Locally

```bash
cd frontend
python3 -m http.server 5500
```

Open:

`http://localhost:5500`

The JavaScript frontend communicates with the deployed AWS API Gateway endpoint. API Gateway must be available and configured to allow the local development origin for live recommendations to work.

## 5. Input and Output

### Example JSON Request

```json
{
  "user_continent": "North America",
  "period_of_stay": "Dec-Feb",
  "traveler_type": "Couples",
  "min_stars": 4,
  "required_amenities": ["Pool", "Spa"]
}
```

Supported continents are Africa, Asia, Europe, North America, Oceania, and South America.

Supported travel periods are `Dec-Feb`, `Mar-May`, `Jun-Aug`, and `Sep-Nov`.

Supported traveler types are Business, Couples, Families, Friends, and Solo.

Available amenities are Pool, Gym, Tennis court, Spa, Casino, and Free internet.

The Python recommender also supports an optional `excluded_amenities` list.

### Recommendation Processing

The model:

1. Filters hotels by minimum star rating and required or excluded amenities.
2. Constructs the 11 input features expected by the trained model.
3. Predicts hotel guest review scores.
4. Sorts qualifying hotels by predicted score.
5. Returns up to three recommendations.

The predicted score represents an estimated guest review score, not the property's official star classification.

## 6. AWS Deployment

### Step 1 — Build and Upload the Docker Image

Configure AWS CLI credentials and use the `us-east-1` Region.

```bash
export AWS_REGION=us-east-1

export ACCOUNT_ID=$(aws sts get-caller-identity \
  --query Account --output text)
```

Create an Amazon ECR repository if it does not already exist:

```bash
aws ecr create-repository \
  --repository-name vegas-hotel-lambda \
  --region "$AWS_REGION"
```

Build the Lambda container image:

```bash
docker buildx build \
  --platform linux/amd64 \
  --provenance=false \
  --load \
  -t vegas-hotel-lambda:v1 .
```

Authenticate Docker with ECR:

```bash
aws ecr get-login-password \
  --region "$AWS_REGION" | \
docker login --username AWS --password-stdin \
  "$ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com"
```

Tag and push the image:

```bash
export IMAGE_URI="$ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com/vegas-hotel-lambda:v1"

docker tag vegas-hotel-lambda:v1 "$IMAGE_URI"
docker push "$IMAGE_URI"
```

### Step 2 — Configure AWS Lambda

Create an IAM execution role named `vegas-hotel-lambda-role` with permission to write basic CloudWatch execution logs.

Create a Lambda function with these settings:

| Setting       | Value                     |
| ------------- | ------------------------- |
| Function name | `vegas-hotel-recommender` |
| Package type  | Container image           |
| Image source  | Amazon ECR                |
| Architecture  | x86_64                    |
| Memory        | 2048 MB                   |
| Timeout       | 30 seconds                |
| Region        | us-east-1                 |

The Docker container includes the Python code, trained model, hotel dataset, and required dependencies.

### Step 3 — Configure API Gateway

Create an Amazon API Gateway HTTP API named `vegas-hotel-api`.

Configure:

- Route: `POST /recommend`
- Integration: `AWS_PROXY` to `vegas-hotel-recommender`
- Payload format: `2.0`
- Stage: `$default`, with automatic deployment enabled
- Lambda resource-based permission allowing invocation by this API
- CORS for the local frontend and deployed CloudFront website
- Throttling rate: 1 request per second
- Throttling burst limit: 2 requests

The deployed endpoint is:

`https://csi0c046d9.execute-api.us-east-1.amazonaws.com/recommend`

The API endpoint is publicly callable. Request throttling helps manage traffic but does not guarantee a spending limit.

### Step 4 — Deploy the Frontend to S3 and CloudFront

Create a private Amazon S3 bucket with Block Public Access enabled.

Upload the frontend files:

```bash
aws s3 sync frontend/ "s3://YOUR_BUCKET_NAME/" \
  --exclude "*" \
  --include "index.html" \
  --include "style.css" \
  --include "script.js"
```

Create an Amazon CloudFront distribution using the S3 bucket as its origin.

Configure the distribution with:

- Default root object: `index.html`
- HTTPS redirect enabled
- Origin Access Control (OAC) with signed S3 requests
- A bucket policy permitting read access from the specific CloudFront distribution

Finally, add the CloudFront HTTPS origin to API Gateway's CORS configuration.

### Step 5 — Test the Deployed API

```bash
curl -X POST \
  "https://csi0c046d9.execute-api.us-east-1.amazonaws.com/recommend" \
  -H "Content-Type: application/json" \
  -d '{
    "user_continent": "North America",
    "period_of_stay": "Dec-Feb",
    "traveler_type": "Couples",
    "min_stars": 4,
    "required_amenities": ["Pool", "Spa"]
  }'
```

A successful response contains a `results` array with up to three hotel recommendations and a `count` field.

## 7. Experiment Reproduction

The experiment compared AWS Lambda memory configurations of **1024 MB and 2048 MB**.

### Experimental Design

| Setting                   | Value                                                                 |
| ------------------------- | --------------------------------------------------------------------- |
| Arm A                     | 1024 MB                                                               |
| Arm B                     | 2048 MB                                                               |
| Runs per arm              | 3                                                                     |
| Measured requests per run | 30                                                                    |
| Total measured requests   | 180                                                                   |
| Request pattern           | Sequential, one-second pause after each request                       |
| Warm-up                   | One unmeasured request before each run                                |
| Run order                 | A1, B1, A2, B2, A3, B3                                                |
| Region                    | us-east-1                                                             |
| Measurements              | HTTP status, total response time, p50, p95, and estimated Lambda cost |

### Step 1 — Change Lambda Memory

Run from AWS CloudShell or a terminal with configured AWS CLI credentials.

For Arm A:

```bash
aws lambda update-function-configuration \
  --function-name vegas-hotel-recommender \
  --memory-size 1024 \
  --region us-east-1

aws lambda wait function-updated-v2 \
  --function-name vegas-hotel-recommender \
  --region us-east-1
```

For Arm B, repeat the same commands with `--memory-size 2048`.

Verify the memory setting before each run.

### Step 2 — Configure the Testing Workload

Run the following commands from the same local computer and internet connection.

```bash
export API_URL="https://csi0c046d9.execute-api.us-east-1.amazonaws.com/recommend"

export REQUEST_BODY='{"user_continent":"North America","period_of_stay":"Dec-Feb","traveler_type":"Couples","min_stars":4,"required_amenities":["Pool","Spa"]}'

mkdir -p experiment_results
```

### Step 3 — Warm Up Lambda

```bash
curl -sS -o /dev/null \
  -X POST "$API_URL" \
  -H "Content-Type: application/json" \
  -d "$REQUEST_BODY" \
  -w "Warm-up HTTP: %{http_code}\n"
```

### Step 4 — Measure 30 Requests

Set `RUN_LABEL` to the correct run name before each test.

```bash
RUN_LABEL="A1"

{
  echo "request_id,http_status,time_total_seconds"

  for i in $(seq 1 30); do
    printf "%s," "$i"

    curl -sS -o /dev/null \
      --max-time 35 \
      -X POST "$API_URL" \
      -H "Content-Type: application/json" \
      -d "$REQUEST_BODY" \
      -w "%{http_code},%{time_total}\n"

    sleep 1
  done
} > "experiment_results/${RUN_LABEL}.csv"
```

Repeat in the order A1, B1, A2, B2, A3, B3, changing Lambda memory and sending a warm-up request before each measured run.

Calculate p50 and p95 response latency from successful HTTP requests. Convert `time_total_seconds` to milliseconds by multiplying by 1000.

The CSV files in `experiment_results/` contain the collected measurements.

### Experimental Findings

- All 180 measured requests returned HTTP 200.
- The 2048 MB configuration had slightly faster median response times overall.
- The 1024 MB configuration had better average and p95 end-to-end response times in this experiment.
- Higher memory allocation did not consistently improve performance.
- The results were influenced by response-time variability, and additional testing would be needed for broader conclusions.

After experimentation, restore Lambda memory to 2048 MB if needed.

## 8. AWS Cost Control

Potential AWS charges include:

| Service            | Billing consideration                                      |
| ------------------ | ---------------------------------------------------------- |
| Amazon S3          | Storage and requests                                       |
| Amazon CloudFront  | Data transfer and requests                                 |
| AWS Lambda         | Requests, billed execution duration, and memory allocation |
| Amazon API Gateway | API requests                                               |
| Amazon ECR         | Container image storage                                    |
| Amazon CloudWatch  | Logs and monitoring usage                                  |

Cost-control measures included:

- Using AWS Lambda instead of a continuously running EC2 server.
- Hosting static website files with Amazon S3 and CloudFront.
- Configuring API Gateway throttling.
- Monitoring execution logs through CloudWatch.
- Using AWS Budgets to monitor spending.

The December 2026 AWS billing dashboard showed approximately $0.01 in month-to-date account charges and a $0.06 monthly forecast when reviewed. These figures are account-level observations, not isolated project costs.

The experiment's Lambda cost comparison used modeled execution costs based on limited billed-duration samples, rather than complete per-run billing measurements.

AWS Budgets and API throttling do not guarantee a maximum spending amount.

## 9. AWS Resource Teardown

After project demonstration and grading, remove the AWS resources to avoid unnecessary charges.

### Frontend Resources

1. Disable the CloudFront distribution.
2. After the distribution is disabled, delete it.
3. Remove the associated Origin Access Control after it is no longer in use.
4. Empty the project's S3 bucket.
5. Delete the empty S3 bucket.

### Backend Resources

1. Delete the project's API Gateway HTTP API and associated routes.
2. Delete the `vegas-hotel-recommender` Lambda function and its Function URL.
3. Delete the `vegas-hotel-lambda` ECR repository and stored container images.
4. Delete the project's CloudWatch log group.
5. Remove IAM roles and policies created exclusively for this project, once they are no longer required.

### Final Cost Verification

After teardown, check AWS Billing and Cost Explorer for remaining usage or charges.

Only delete resources created specifically for this project. Do not delete shared AWS account resources, unrelated monitoring tools, or budgets used by other projects.

## 10. Limitations and Future Improvements

This application uses historical hotel data rather than real-time information.

Potential future improvements include:

- Expanding the hotel dataset.
- Updating the model with recent hotel reviews.
- Filtering closed or unavailable hotels.
- Adding photographs, current prices, and booking links.
- Testing more Lambda memory configurations.
- Testing concurrent requests and higher traffic volumes.
- Improving API protection and monitoring.

## 11. Project Conclusion

This project demonstrates how a machine learning model can be transformed into a deployed cloud application using AWS.

By integrating Amazon S3, CloudFront, API Gateway, Lambda, ECR, and Docker, the system provides an interactive website capable of generating personalized hotel recommendations.

The Lambda memory experiment also demonstrated the importance of measuring cloud resource performance rather than assuming that allocating additional resources always improves response times.
