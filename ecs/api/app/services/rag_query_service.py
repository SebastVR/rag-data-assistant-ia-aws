import json
import time
import uuid
from hashlib import sha256
from math import sqrt
from urllib.parse import urlparse

import boto3
from opensearchpy import OpenSearch, RequestsHttpConnection
from requests_aws4auth import AWS4Auth

from app.config.settings import settings


class RagQueryService:
    def __init__(self):
        self.os = self._build_opensearch_client()
        self.dynamodb = self._build_dynamodb_resource()
        self.sessions_table = (
            self.dynamodb.Table(settings.dynamodb_sessions_table)
            if settings.dynamodb_sessions_table
            else None
        )
        if settings.is_dev and self.sessions_table:
            self._ensure_local_sessions_table()

        self.bedrock = (
            None
            if settings.is_dev
            else boto3.client("bedrock-runtime", region_name=settings.aws_region)
        )
        self.sagemaker = (
            None
            if settings.is_dev
            else boto3.client("sagemaker-runtime", region_name=settings.aws_region)
        )

    def _build_opensearch_client(self) -> OpenSearch:
        if settings.is_dev:
            parsed = urlparse(settings.local_opensearch_url)
            use_ssl = parsed.scheme == "https"
            client_kwargs = {
                "hosts": [{"host": parsed.hostname or "opensearch", "port": parsed.port or 9200}],
                "use_ssl": use_ssl,
                "verify_certs": use_ssl,
                "connection_class": RequestsHttpConnection,
            }
            if settings.local_opensearch_username:
                client_kwargs["http_auth"] = (
                    settings.local_opensearch_username,
                    settings.local_opensearch_password,
                )
            return OpenSearch(**client_kwargs)

        creds = boto3.Session().get_credentials()
        auth = AWS4Auth(
            creds.access_key,
            creds.secret_key,
            settings.aws_region,
            "es",
            session_token=creds.token,
        )
        return OpenSearch(
            hosts=[{"host": settings.opensearch_endpoint, "port": 443}],
            http_auth=auth,
            use_ssl=True,
            verify_certs=True,
            connection_class=RequestsHttpConnection,
        )

    def _build_dynamodb_resource(self):
        if settings.is_dev:
            return boto3.resource(
                "dynamodb",
                region_name=settings.aws_region,
                endpoint_url=settings.local_dynamodb_endpoint,
                aws_access_key_id=settings.local_aws_access_key_id,
                aws_secret_access_key=settings.local_aws_secret_access_key,
            )
        return boto3.resource("dynamodb", region_name=settings.aws_region)

    def _ensure_local_sessions_table(self):
        table_name = settings.dynamodb_sessions_table
        if not table_name:
            return
        try:
            self.dynamodb.meta.client.describe_table(TableName=table_name)
            return
        except self.dynamodb.meta.client.exceptions.ResourceNotFoundException:
            pass

        self.dynamodb.create_table(
            TableName=table_name,
            KeySchema=[
                {"AttributeName": "session_id", "KeyType": "HASH"},
                {"AttributeName": "message_id", "KeyType": "RANGE"},
            ],
            AttributeDefinitions=[
                {"AttributeName": "session_id", "AttributeType": "S"},
                {"AttributeName": "message_id", "AttributeType": "S"},
            ],
            BillingMode="PAY_PER_REQUEST",
        )

    def _local_embed(self, text: str):
        dim = max(8, settings.local_embedding_dim)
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

    def _local_llm(self, question: str, contexts: list[str]):
        if not contexts:
            return (
                "No encontre contexto relevante en el indice local. "
                "Carga documentos y vuelve a intentar."
            )
        preview = " ".join(contexts)[:700]
        return (
            "[LOCAL-DEV] Respuesta generada sin Bedrock/SageMaker. "
            f"Pregunta: {question}\n"
            f"Contexto encontrado: {preview}"
        )

    def _embed(self, text: str):
        if settings.is_dev:
            return self._local_embed(text)

        if settings.use_bedrock:
            r = self.bedrock.invoke_model(
                modelId=settings.bedrock_embedding_model,
                body=json.dumps({"inputText": text}),
            )
            return json.loads(r["body"].read())["embedding"]

        r = self.sagemaker.invoke_endpoint(
            EndpointName=settings.sagemaker_embedding_endpoint,
            ContentType="application/json",
            Body=json.dumps({"inputs": text}),
        )
        return json.loads(r["Body"].read().decode("utf-8")).get("embeddings", [])

    def _llm(self, prompt: str):
        if settings.is_dev:
            return ""

        if settings.use_bedrock:
            r = self.bedrock.invoke_model(
                modelId=settings.bedrock_llm_model,
                body=json.dumps(
                    {
                        "anthropic_version": "bedrock-2023-05-31",
                        "max_tokens": 500,
                        "messages": [{"role": "user", "content": prompt}],
                    }
                ),
            )
            body = json.loads(r["body"].read())
            return body["content"][0]["text"]

        r = self.sagemaker.invoke_endpoint(
            EndpointName=settings.sagemaker_llm_endpoint,
            ContentType="application/json",
            Body=json.dumps({"inputs": prompt}),
        )
        return json.loads(r["Body"].read().decode("utf-8")).get("generated_text", "")

    def query(self, question: str, top_k: int, session_id: str | None = None):
        session_id = session_id or str(uuid.uuid4())
        start = time.time()
        vector = self._embed(question)

        search_body = {
            "size": top_k,
            "query": {
                "knn": {
                    "embedding": {
                        "vector": vector,
                        "k": top_k,
                    }
                }
            },
        }
        try:
            rs = self.os.search(index=settings.opensearch_index, body=search_body)
        except Exception:
            rs = {"hits": {"hits": []}}
        hits = []
        contexts = []
        for h in rs.get("hits", {}).get("hits", []):
            src = h.get("_source", {})
            txt = src.get("content", "")
            hits.append(
                {
                    "score": float(h.get("_score", 0.0)),
                    "content": txt,
                    "metadata": {"document_id": src.get("document_id")},
                }
            )
            contexts.append(txt)

        prompt_context = "\n\n".join(contexts)
        prompt = (
            "Responde la pregunta usando solo el contexto. Si no hay informacion, dilo claramente.\n\n"
            f"Contexto:\n{prompt_context}\n\n"
            f"Pregunta:\n{question}"
        )
        answer = self._local_llm(question, contexts) if settings.is_dev else self._llm(prompt)

        if self.sessions_table is not None:
            self.sessions_table.put_item(
                Item={
                    "session_id": session_id,
                    "message_id": str(uuid.uuid4()),
                    "question": question,
                    "answer": answer,
                    "latency_ms": int((time.time() - start) * 1000),
                    "ttl": int(time.time()) + 30 * 24 * 3600,
                }
            )

        return {"answer": answer, "session_id": session_id, "hits": hits}
