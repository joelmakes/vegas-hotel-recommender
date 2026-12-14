
# Use AWS Lambda's Python 3.13 environment
FROM public.ecr.aws/lambda/python:3.13

# Copy our dependency list
COPY requirements.txt ${LAMBDA_TASK_ROOT}/

# Install the Python libraries
RUN pip install --no-cache-dir -r requirements.txt

# Copy our application files
COPY lambda_function.py recommender.py ${LAMBDA_TASK_ROOT}/
COPY hotel_model.joblib hotels.json model_info.json ${LAMBDA_TASK_ROOT}/

# Tell AWS Lambda which function to execute
CMD ["lambda_function.lambda_handler"]
