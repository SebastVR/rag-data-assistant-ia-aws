"""Servicio para indexar documentos scrapeados en OpenSearch."""
import json
import time
import uuid
from hashlib import sha256
from math import sqrt
from typing import Any, Dict, List
from urllib.parse import urlparse

import boto3
from opensearchpy import OpenSearch, RequestsHttpConnection
from requests_aws4auth import AWS4Auth

from app.config.settings import settings


class OpenSearchIndexingService:
    """Servicio para indexar documentos en OpenSearch."""

    def __init__(self):
        self.os = self._build_opensearch_client()
        self.s3_client = self._build_s3_client()

    def _build_opensearch_client(self) -> OpenSearch:
        """Construye cliente de OpenSearch para dev o prod."""
        if settings.is_dev:
            parsed = urlparse(settings.local_opensearch_url)
            use_ssl = parsed.scheme == "https"
            client_kwargs = {
                "hosts": [
                    {"host": parsed.hostname or "opensearch", "port": parsed.port or 9200}
                ],
                "use_ssl": use_ssl,
                "verify_certs": use_ssl,
                "connection_class": RequestsHttpConnection,
            }
            # Agregar auth si está configurado
            if hasattr(settings, "local_opensearch_username") and settings.local_opensearch_username:
                client_kwargs["http_auth"] = (
                    settings.local_opensearch_username,
                    settings.local_opensearch_password,
                )
            return OpenSearch(**client_kwargs)

        # Producción: usar AWS auth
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

    def _build_s3_client(self):
        """Construye cliente de S3/MinIO según el entorno."""
        if settings.is_dev:
            return boto3.client(
                "s3",
                endpoint_url=settings.s3_endpoint_url,
                aws_access_key_id=settings.aws_access_key_id,
                aws_secret_access_key=settings.aws_secret_access_key,
            )
        return boto3.client("s3", region_name=settings.aws_region)

    def _local_embed(self, text: str) -> List[float]:
        """Genera embeddings simples para desarrollo local."""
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

    def _embed(self, text: str) -> List[float]:
        """Genera embeddings para un texto (local o remoto)."""
        if settings.is_dev:
            return self._local_embed(text)

        # Aquí iría la integración con Bedrock/SageMaker para embeddings
        # Por ahora retornamos embeddings locales
        return self._local_embed(text)

    def ensure_index_exists(self, index_name: str = None):
        """Asegura que el índice de OpenSearch exista con la configuración correcta."""
        index_name = index_name or settings.opensearch_index

        if self.os.indices.exists(index=index_name):
            return {"status": "index_already_exists", "index": index_name}

        # Crear índice con mapping para vectores
        mapping = {
            "settings": {
                "index": {
                    "knn": True,
                    "knn.algo_param.ef_search": 100,
                }
            },
            "mappings": {
                "properties": {
                    "document_id": {"type": "keyword"},
                    "url": {"type": "keyword"},
                    "title": {"type": "text"},
                    "content": {"type": "text"},
                    "content_snippet": {"type": "text"},
                    "domain": {"type": "keyword"},
                    "scraped_at": {"type": "date"},
                    "embedding": {
                        "type": "knn_vector",
                        "dimension": settings.local_embedding_dim,
                        "method": {
                            "name": "hnsw",
                            "space_type": "l2",
                            "engine": "nmslib",
                            "parameters": {"ef_construction": 128, "m": 24},
                        },
                    },
                }
            },
        }

        self.os.indices.create(index=index_name, body=mapping)
        return {"status": "index_created", "index": index_name}

    def index_document(
        self,
        doc_id: str,
        url: str,
        title: str,
        content: str,
        domain: str,
        index_name: str = None,
    ) -> Dict[str, Any]:
        """Indexa un documento individual en OpenSearch."""
        index_name = index_name or settings.opensearch_index

        # Generar embedding del contenido
        embedding = self._embed(content[:1000])  # Limitar a primeros 1000 chars

        # Preparar documento
        doc = {
            "document_id": doc_id,
            "url": url,
            "title": title,
            "content": content,
            "content_snippet": content[:500],  # Snippet para preview
            "domain": domain,
            "scraped_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "embedding": embedding,
        }

        # Indexar en OpenSearch
        response = self.os.index(index=index_name, id=doc_id, body=doc)

        return {
            "document_id": doc_id,
            "status": response.get("result"),
            "index": index_name,
        }

    def index_documents_from_s3(
        self, bucket: str, prefix: str, domain: str, index_name: str = None
    ) -> Dict[str, Any]:
        """Indexa múltiples documentos desde S3/MinIO en OpenSearch."""
        index_name = index_name or settings.opensearch_index

        # Asegurar que el índice existe
        self.ensure_index_exists(index_name)

        # Listar objetos en S3
        try:
            response = self.s3_client.list_objects_v2(Bucket=bucket, Prefix=prefix)
        except Exception as e:
            return {"error": f"Error listing S3 objects: {str(e)}", "indexed": 0}

        if "Contents" not in response:
            return {"error": "No documents found in S3", "indexed": 0}

        indexed_count = 0
        errors = []

        for obj in response["Contents"]:
            key = obj["Key"]

            # Solo procesar archivos HTML o JSON
            if not (key.endswith(".html") or key.endswith(".json")):
                continue

            try:
                # Descargar contenido
                s3_obj = self.s3_client.get_object(Bucket=bucket, Key=key)
                content = s3_obj["Body"].read().decode("utf-8")

                # Generar ID único para el documento
                doc_id = str(uuid.uuid4())

                # Extraer título (puede mejorarse con BeautifulSoup)
                title = key.split("/")[-1].replace(".html", "").replace(".json", "")

                # Si es JSON, extraer campos específicos
                if key.endswith(".json"):
                    try:
                        data = json.loads(content)
                        if isinstance(data, dict):
                            content = data.get("content", content)
                            title = data.get("title", title)
                    except json.JSONDecodeError:
                        pass

                # Indexar documento
                self.index_document(
                    doc_id=doc_id,
                    url=f"s3://{bucket}/{key}",
                    title=title,
                    content=content,
                    domain=domain,
                    index_name=index_name,
                )

                indexed_count += 1

            except Exception as e:
                errors.append({"key": key, "error": str(e)})

        return {
            "indexed": indexed_count,
            "errors": errors if errors else None,
            "index": index_name,
            "bucket": bucket,
            "prefix": prefix,
        }

    def search_documents(
        self, query: str, top_k: int = 5, index_name: str = None
    ) -> List[Dict[str, Any]]:
        """Busca documentos similares en OpenSearch usando embeddings."""
        index_name = index_name or settings.opensearch_index

        # Generar embedding de la consulta
        vector = self._embed(query)

        # Búsqueda KNN en OpenSearch
        search_body = {
            "size": top_k,
            "query": {"knn": {"embedding": {"vector": vector, "k": top_k}}},
        }

        try:
            rs = self.os.search(index=index_name, body=search_body)
        except Exception as e:
            return []

        # Extraer hits
        hits = []
        for h in rs.get("hits", {}).get("hits", []):
            src = h.get("_source", {})
            hits.append(
                {
                    "score": float(h.get("_score", 0.0)),
                    "document_id": src.get("document_id"),
                    "url": src.get("url"),
                    "title": src.get("title"),
                    "content": src.get("content"),
                    "content_snippet": src.get("content_snippet"),
                    "domain": src.get("domain"),
                }
            )

        return hits
