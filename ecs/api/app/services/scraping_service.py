"""Servicio de scraping simplificado para el proyecto AWS."""

import json
import time
import uuid
from typing import Dict, List, Set
from urllib.parse import urljoin, urlparse

import boto3
import requests
from bs4 import BeautifulSoup


class ScrapingService:
    """Servicio para scrapear páginas web y guardar en S3/MinIO."""

    def __init__(
        self,
        s3_endpoint_url: str = None,
        aws_access_key_id: str = None,
        aws_secret_access_key: str = None,
        region_name: str = "us-east-1",
    ):
        """Inicializa el servicio de scraping."""
        if s3_endpoint_url:
            # MinIO local
            self.s3_client = boto3.client(
                "s3",
                endpoint_url=s3_endpoint_url,
                aws_access_key_id=aws_access_key_id,
                aws_secret_access_key=aws_secret_access_key,
            )
        else:
            # AWS S3
            self.s3_client = boto3.client("s3", region_name=region_name)

        self.session = requests.Session()
        self.session.headers.update(
            {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                "Accept-Language": "es-CO,es;q=0.9,en;q=0.8",
            }
        )

    def _extract_domain(self, url: str) -> str:
        """Extrae el dominio de una URL."""
        netloc = urlparse(url).netloc
        if netloc.startswith("www."):
            netloc = netloc[4:]
        return netloc

    def _is_internal_link(self, href: str, base_domain: str) -> bool:
        """Determina si un enlace es interno al dominio base."""
        if not href:
            return False
        if href.startswith("/"):
            return True
        if base_domain in href:
            return True
        return False

    def _extract_text_from_html(self, html: str) -> Dict[str, str]:
        """Extrae texto limpio y título de HTML."""
        soup = BeautifulSoup(html, "html.parser")

        # Remover scripts y estilos
        for script in soup(["script", "style"]):
            script.decompose()

        # Extraer título
        title = soup.find("title")
        title_text = title.get_text().strip() if title else "Sin título"

        # Extraer texto del body
        body = soup.find("body")
        if body:
            text = body.get_text(separator="\n", strip=True)
        else:
            text = soup.get_text(separator="\n", strip=True)

        # Limpiar texto
        lines = [line.strip() for line in text.split("\n") if line.strip()]
        clean_text = "\n".join(lines)

        return {"title": title_text, "content": clean_text}

    def crawl_and_save(
        self,
        start_url: str,
        bucket: str,
        prefix: str,
        max_pages: int = 10,
        timeout: int = 20,
        delay: float = 1.0,
    ) -> Dict:
        """
        Crawlea un sitio y guarda los resultados en S3/MinIO.

        Args:
            start_url: URL inicial
            bucket: Bucket de S3/MinIO
            prefix: Prefijo/carpeta para guardar archivos
            max_pages: Máximo de páginas a scrapear
            timeout: Timeout para requests
            delay: Delay entre requests

        Returns:
            Dict con resumen del scraping
        """
        domain = self._extract_domain(start_url)
        visited: Set[str] = set()
        queue: List[str] = [start_url]
        scraped_pages = []
        page_count = 0

        while queue and page_count < max_pages:
            url = queue.pop(0)

            if url in visited:
                continue

            visited.add(url)

            try:
                # Fetch página
                response = self.session.get(url, timeout=timeout)
                response.raise_for_status()

                html = response.text

                # Extraer texto limpio
                extracted = self._extract_text_from_html(html)

                # Guardar en S3/MinIO
                doc_id = str(uuid.uuid4())
                file_name = f"{doc_id}.json"
                s3_key = f"{prefix}/{file_name}"

                # Preparar documento
                document = {
                    "document_id": doc_id,
                    "url": url,
                    "title": extracted["title"],
                    "content": extracted["content"],
                    "domain": domain,
                    "scraped_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                }

                # Subir a S3
                self.s3_client.put_object(
                    Bucket=bucket,
                    Key=s3_key,
                    Body=json.dumps(document, ensure_ascii=False).encode("utf-8"),
                    ContentType="application/json",
                )

                scraped_pages.append(
                    {"url": url, "title": extracted["title"], "s3_key": s3_key}
                )

                page_count += 1

                # Extraer enlaces internos
                soup = BeautifulSoup(html, "html.parser")
                for link in soup.find_all("a", href=True):
                    href = link["href"]
                    if self._is_internal_link(href, domain):
                        full_url = urljoin(url, href)
                        if full_url not in visited and full_url not in queue:
                            queue.append(full_url)

                # Delay entre requests
                time.sleep(delay)

            except Exception as e:
                print(f"Error scraping {url}: {str(e)}")
                continue

        # Guardar manifiesto
        manifest = {
            "start_url": start_url,
            "domain": domain,
            "pages_scraped": page_count,
            "scraped_pages": scraped_pages,
            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        }

        manifest_key = f"{prefix}/manifest.json"
        self.s3_client.put_object(
            Bucket=bucket,
            Key=manifest_key,
            Body=json.dumps(manifest, ensure_ascii=False).encode("utf-8"),
            ContentType="application/json",
        )

        return {
            "status": "completed",
            "pages_scraped": page_count,
            "bucket": bucket,
            "prefix": prefix,
            "manifest_key": manifest_key,
        }
