import json
import os
import boto3
from hashlib import sha256
from math import sqrt


def is_dev_mode() -> bool:
    return os.getenv("APP_ENV", "prod").strip().lower() in {"dev", "development", "local"}


def get_s3_client():
    if is_dev_mode():
        return boto3.client(
            "s3",
            endpoint_url=os.getenv("S3_ENDPOINT_URL", "http://localhost:9000"),
            aws_access_key_id=os.getenv("AWS_ACCESS_KEY_ID", "minioadmin"),
            aws_secret_access_key=os.getenv("AWS_SECRET_ACCESS_KEY", "minioadmin"),
            region_name=os.getenv("AWS_REGION", "us-east-1"),
        )
    return boto3.client("s3")


s3 = get_s3_client()
bedrock = None if is_dev_mode() else boto3.client("bedrock-runtime")
sagemaker = None if is_dev_mode() else boto3.client("sagemaker-runtime")


def local_embed(text: str, dim: int = 384):
    out = []
    seed = text.strip() or "empty"
    cursor = 0
    while len(out) < dim:
        digest = sha256(f"{seed}:{cursor}".encode("utf-8")).digest()
        for b in digest:
            out.append((b / 127.5) - 1.0)
            if len(out) >= dim:
                break
        cursor += 1

    norm = sqrt(sum(v * v for v in out)) or 1.0
    return [v / norm for v in out]


def bedrock_embed(text: str, model_id: str):
    resp = bedrock.invoke_model(modelId=model_id, body=json.dumps({"inputText": text}))
    body = json.loads(resp["body"].read())
    return body["embedding"]


def sagemaker_embed(text: str, endpoint: str):
    resp = sagemaker.invoke_endpoint(
        EndpointName=endpoint,
        ContentType="application/json",
        Body=json.dumps({"inputs": text}),
    )
    body = json.loads(resp["Body"].read().decode("utf-8"))
    return body.get("embeddings", [])


def lambda_handler(event, context):
    bucket = event["bucket"]
    key = event["key"]
    document_id = event["document_id"]

    use_bedrock = os.environ.get("USE_BEDROCK", "true").lower() == "true"
    bedrock_model = os.environ.get(
        "BEDROCK_EMBEDDING_MODEL", "amazon.titan-embed-text-v1"
    )
    sagemaker_endpoint = os.environ.get("SAGEMAKER_EMBEDDING_ENDPOINT", "")
    embeddings_bucket = os.environ["EMBEDDINGS_BUCKET"]
    local_embedding_dim = int(os.environ.get("LOCAL_EMBEDDING_DIM", "384"))

    obj = s3.get_object(Bucket=bucket, Key=key)
    payload = json.loads(obj["Body"].read().decode("utf-8"))
    chunks = payload.get("chunks", [])

    vectors = []
    for chunk in chunks:
        if is_dev_mode():
            vectors.append(local_embed(chunk, dim=local_embedding_dim))
        elif use_bedrock:
            vectors.append(bedrock_embed(chunk, bedrock_model))
        else:
            vectors.append(sagemaker_embed(chunk, sagemaker_endpoint))

    out_key = f"embeddings/{document_id}.json"
    s3.put_object(
        Bucket=embeddings_bucket,
        Key=out_key,
        Body=json.dumps(
            {"document_id": document_id, "chunks": chunks, "embeddings": vectors}
        ).encode("utf-8"),
        ContentType="application/json",
    )

    return {
        "embeddings_bucket": embeddings_bucket,
        "embeddings_key": out_key,
        "count": len(vectors),
    }
