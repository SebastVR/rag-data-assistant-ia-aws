import json
import os
import uuid
import boto3


def get_sfn_client():
    return boto3.client("stepfunctions")


sfn = get_sfn_client()


def lambda_handler(event, context):
    app_env = os.getenv("APP_ENV", "prod").strip().lower()
    is_dev = app_env in {"dev", "development", "local"}
    state_machine_arn = os.environ.get("STATE_MACHINE_ARN", "")

    if is_dev or not state_machine_arn:
        records = []
        for record in event.get("Records", []):
            records.append(
                {
                    "bucket": record["s3"]["bucket"]["name"],
                    "key": record["s3"]["object"]["key"],
                    "document_id": str(uuid.uuid4()),
                }
            )
        return {
            "statusCode": 200,
            "mode": "dev",
            "message": "Step Functions no se ejecuta en modo local.",
            "records": records,
        }

    for record in event.get("Records", []):
        bucket = record["s3"]["bucket"]["name"]
        key = record["s3"]["object"]["key"]
        document_id = str(uuid.uuid4())

        sfn.start_execution(
            stateMachineArn=state_machine_arn,
            input=json.dumps(
                {"bucket": bucket, "key": key, "document_id": document_id}
            ),
        )

    return {"statusCode": 200}
