from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.services.metrics import render_prometheus_metrics

router = APIRouter(tags=["system"])


@router.get("/metrics")
def metrics(db: Session = Depends(get_db)):
    return Response(
        content=render_prometheus_metrics(db),
        media_type="text/plain; version=0.0.4",
    )

