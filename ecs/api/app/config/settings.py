import os


class Settings:
    app_name = os.getenv("APP_NAME", "rag-data-assistant-aws")
    app_env = os.getenv("APP_ENV", "prod").strip().lower()
    aws_region = os.getenv("AWS_REGION", "us-east-1")

    opensearch_endpoint = os.getenv("OPENSEARCH_ENDPOINT", "")
    opensearch_index = os.getenv("OPENSEARCH_INDEX", "rag-documents")
    local_opensearch_url = os.getenv("LOCAL_OPENSEARCH_URL", "http://opensearch:9200")
    local_opensearch_username = os.getenv("LOCAL_OPENSEARCH_USERNAME", "")
    local_opensearch_password = os.getenv("LOCAL_OPENSEARCH_PASSWORD", "")

    dynamodb_sessions_table = os.getenv("DYNAMODB_SESSIONS_TABLE", "")
    local_dynamodb_endpoint = os.getenv(
        "LOCAL_DYNAMODB_ENDPOINT", "http://dynamodb-local:8000"
    )
    local_aws_access_key_id = os.getenv("LOCAL_AWS_ACCESS_KEY_ID", "local")
    local_aws_secret_access_key = os.getenv("LOCAL_AWS_SECRET_ACCESS_KEY", "local")

    # S3/MinIO configuration
    s3_endpoint_url = os.getenv("S3_ENDPOINT_URL", "")
    aws_access_key_id = os.getenv("AWS_ACCESS_KEY_ID", "")
    aws_secret_access_key = os.getenv("AWS_SECRET_ACCESS_KEY", "")
    raw_bucket = os.getenv("RAW_BUCKET", "rag-raw-local")
    processed_bucket = os.getenv("PROCESSED_BUCKET", "rag-processed-local")
    embeddings_bucket = os.getenv("EMBEDDINGS_BUCKET", "rag-embeddings-local")

    use_bedrock = os.getenv("USE_BEDROCK", "true").lower() == "true"
    bedrock_embedding_model = os.getenv(
        "BEDROCK_EMBEDDING_MODEL", "amazon.titan-embed-text-v1"
    )
    bedrock_llm_model = os.getenv(
        "BEDROCK_LLM_MODEL", "anthropic.claude-3-sonnet-20240229-v1:0"
    )

    sagemaker_embedding_endpoint = os.getenv("SAGEMAKER_EMBEDDING_ENDPOINT", "")
    sagemaker_llm_endpoint = os.getenv("SAGEMAKER_LLM_ENDPOINT", "")
    local_embedding_dim = int(os.getenv("LOCAL_EMBEDDING_DIM", "384"))
    local_llm_provider = os.getenv("LOCAL_LLM_PROVIDER", "echo")

    # OpenAI configuration
    openai_api_key = os.getenv("OPENAI_API_KEY", "")
    openai_model = os.getenv("OPENAI_MODEL", "gpt-4o-mini")

    @property
    def is_dev(self) -> bool:
        return self.app_env in {"dev", "development", "local"}

    @property
    def is_prod(self) -> bool:
        return not self.is_dev


settings = Settings()
