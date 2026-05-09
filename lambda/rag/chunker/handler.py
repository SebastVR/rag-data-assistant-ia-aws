import json
import os
import re
import boto3


def get_s3_client():
    app_env = os.getenv("APP_ENV", "prod").strip().lower()
    if app_env in {"dev", "development", "local"}:
        return boto3.client(
            "s3",
            endpoint_url=os.getenv("S3_ENDPOINT_URL", "http://localhost:9000"),
            aws_access_key_id=os.getenv("AWS_ACCESS_KEY_ID", "minioadmin"),
            aws_secret_access_key=os.getenv("AWS_SECRET_ACCESS_KEY", "minioadmin"),
            region_name=os.getenv("AWS_REGION", "us-east-1"),
        )
    return boto3.client("s3")


s3 = get_s3_client()


def split_text(text: str, chunk_size: int = 1200, overlap: int = 150):
    text = re.sub(r"\s+", " ", text).strip()
    chunks = []
    start = 0
    while start < len(text):
        end = min(len(text), start + chunk_size)
        chunks.append(text[start:end])
        if end == len(text):
            break
        start = max(0, end - overlap)
    return chunks


def lambda_handler(event, context):
    bucket = event["bucket"]
    key = event["key"]
    document_id = event["document_id"]
    processed_bucket = os.environ["PROCESSED_BUCKET"]

    raw_obj = s3.get_object(Bucket=bucket, Key=key)
    raw_bytes = raw_obj["Body"].read()

    try:
        payload = json.loads(raw_bytes.decode("utf-8"))
        text = payload.get("text", "")
    except Exception:
        text = raw_bytes.decode("utf-8", errors="ignore")

    chunks = split_text(text)
    out_key = f"chunks/{document_id}.json"

    s3.put_object(
        Bucket=processed_bucket,
        Key=out_key,
        Body=json.dumps({
            "document_id": document_id,
            "chunks": chunks,
            "source": {"bucket": bucket, "key": key}
        }).encode("utf-8"),
        ContentType="application/json"
    )

    return {
        "chunked_bucket": processed_bucket,
        "chunked_key": out_key,
        "num_chunks": len(chunks)
    }
