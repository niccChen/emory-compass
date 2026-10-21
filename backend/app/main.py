from __future__ import annotations

from datetime import datetime

from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from app.agent.pipeline import run_search
from app.agent.runtime import AssetError
from app.models import CatalogRecordResponse, RankedRecordResponse, SearchRequest, SearchResponseWithLifecycle
from app.services.catalog import CatalogRepository, catalog_for
from app.services.lifecycle import get_current_time, to_catalog_response
from app.settings import Settings, get_settings


app = FastAPI(title="Emory Academic & Career Compass API", version="0.1.0")
settings = get_settings()
allowed_origins = sorted(
    {
        settings.frontend_origin.rstrip("/"),
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    }
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def get_catalog(config: Settings = Depends(get_settings)) -> CatalogRepository:
    try:
        return catalog_for(config)
    except Exception as exc:  # missing SUPABASE_DB_URL, network or auth failure
        raise HTTPException(status_code=503, detail=f"Catalog source '{config.compass_catalog_source}' is unavailable: "
                            f"{exc}. Set SUPABASE_DB_URL, or COMPASS_CATALOG_SOURCE=json to use the bundled file.") from exc


@app.get("/api/health")
def health(catalog: CatalogRepository = Depends(get_catalog), now: datetime = Depends(get_current_time),
           config: Settings = Depends(get_settings)) -> dict:
    records = [to_catalog_response(record, now) for record in catalog.list_all()]
    stale = sum(record.lifecycle_status == "stale" for record in records)
    expired = sum(record.lifecycle_status == "expired" for record in records)
    return {"status": "ok", "catalog_records": len(records), "visible_records": len(records) - expired,
            "stale_records": stale, "expired_records": expired, "mode": "source-grounded",
            "catalog_source": config.compass_catalog_source}


@app.get("/api/catalog", response_model=list[CatalogRecordResponse])
def catalog_records(include_expired: bool = False, catalog: CatalogRepository = Depends(get_catalog),
                    now: datetime = Depends(get_current_time)) -> list[CatalogRecordResponse]:
    records = [to_catalog_response(record, now) for record in catalog.list_all()]
    return [record for record in records if include_expired or record.lifecycle_status != "expired"]


@app.get("/api/ai/status")
def ai_status(config: Settings = Depends(get_settings)) -> dict:
    """Configuration only; never claims a configured key has been authenticated."""
    status = "disabled" if config.compass_llm_mode == "off" else (
        "configured" if config.openai_api_key.strip() else "not_configured")
    return {"provider": "openai", "model": config.openai_model, "mode": config.compass_llm_mode,
            "key_configured": bool(config.openai_api_key.strip()), "status": status}


@app.post("/api/search", response_model=SearchResponseWithLifecycle)
def search(request: SearchRequest, catalog: CatalogRepository = Depends(get_catalog),
           config: Settings = Depends(get_settings), now: datetime = Depends(get_current_time)) -> SearchResponseWithLifecycle:
    try:
        response = run_search(request, catalog, settings=config, now=now)
        results = [RankedRecordResponse(**result.model_dump(exclude={"record"}),
                                       record=to_catalog_response(result.record, now)) for result in response.results]
        return SearchResponseWithLifecycle(**response.model_dump(exclude={"results"}), results=results)
    except AssetError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
