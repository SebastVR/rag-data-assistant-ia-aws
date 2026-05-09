import json
import os
import boto3
from opensearchpy import OpenSearch, RequestsHttpConnection
from requests_aws4auth import AWS4Auth
from urllib.parse import urlparse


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


def get_client():
    app_env = os.getenv("APP_ENV", "prod").strip().lower()
    endpoint = os.environ["OPENSEARCH_ENDPOINT"]
    region = os.environ.get("AWS_REGION", "us-east-1")

    if app_env in {"dev", "development", "local"}:
        parsed = urlparse(endpoint if endpoint.startswith("http") else f"http://{endpoint}")
        return OpenSearch(
            hosts=[{"host": parsed.hostname or "localhost", "port": parsed.port or 9200}],
            use_ssl=parsed.scheme == "https",
            verify_certs=False,
            connection_class=RequestsHttpConnection,
        )

    creds = boto3.Session().get_credentials()
    auth = AWS4Auth(creds.access_key, creds.secret_key, region, "es", session_token=creds.token)
    return OpenSearch(
        hosts=[{"host": endpoint, "port": 443}],
        http_auth=auth,
        use_ssl=True,
        verify_certs=True,
        connection_class=RequestsHttpConnection,
    )


def ensure_index(client, index_name, dimension):
    if client.indices.exists(index=index_name):
        return
    body = {
        "settings": {"index": {"knn": True}},
        "mappings": {
            "properties": {
                "document_id": {"type": "keyword"},
                "content": {"type": "text"},
                "embedding": {"type": "knn_vector", "dimension": dimension}
            }
        }
    }
    client.indices.create(index=index_name, body=body)


def lambda_handler(event, context):
    bucket = event["embeddings_bucket"]
    key = event["embeddings_key"]
    document_id = event["document_id"]
    index_name = os.environ.get("OPENSEARCH_INDEX", "rag-documents")

    obj = s3.get_object(Bucket=bucket, Key=key)
    payload = json.loads(obj["Body"].read().decode("utf-8"))
    chunks = payload.get("chunks", [])
    embeddings = payload.get("embeddings", [])

    if not embeddings:
        return {"indexed": 0, "index": index_name}

    client = get_client()
    ensure_index(client, index_name, len(embeddings[0]))

    bulk = []
    for i, (chunk, emb) in enumerate(zip(chunks, embeddings)):
        doc_id = f"{document_id}_{i}"
        bulk.append({"index": {"_index": index_name, "_id": doc_id}})
        bulk.append({
            "document_id": document_id,
            "content": chunk,
            "embedding": emb
        })

    result = client.bulk(body=bulk)
    failed = sum(1 for item in result.get("items", []) if item.get("index", {}).get("error"))
    return {"indexed": len(chunks) - failed, "failed": failed, "index": index_name}
