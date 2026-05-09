from fastapi import APIRouter
import boto3

from app.config.settings import settings

router = APIRouter(prefix="/api/v1/analytics", tags=["analytics"])


@router.get("/pipeline-metrics")
def pipeline_metrics():
    cw = boto3.client("cloudwatch", region_name=settings.aws_region)
    return {
        "namespace": "RAG/Pipeline",
        "note": "Consultar dashboard en CloudWatch para series completas",
    }
