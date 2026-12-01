# THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
# A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
# - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li

from __future__ import annotations

from datetime import datetime

from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from app.agent.pipeline import run_search, SearchSessionExpiredError
from app.agent.pipeline import _sessions, _session_lock
from app.agent.retrieval import filter_records
from app.models import RankedRecord, SearchFilters
import time
import uuid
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
    except SearchSessionExpiredError as exc:
        raise HTTPException(status_code=409, detail={"code": "search_session_expired", "message": str(exc)}) from exc
    except AssetError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


class RestoreSearch(BaseModel):
    record_ids: list[str] = Field(default_factory=list, max_length=20)
    compared_ids: list[str] = Field(default_factory=list, max_length=4)
    last_query: str = Field(default="", max_length=4000)
    clarification_query: str = Field(default="", max_length=4000)


@app.post("/api/search/restore")
def restore_search(request: RestoreSearch, catalog: CatalogRepository = Depends(get_catalog),
                   config: Settings = Depends(get_settings), now: datetime = Depends(get_current_time)):
    # Client snapshots supply IDs only. Rehydrate current public catalog records,
    # never trust stored descriptions, URLs, scores or private account data.
    records = {r.id: r for r in filter_records(catalog.list_all(), SearchFilters(), now)}
    ids = list(dict.fromkeys(request.record_ids))
    ranked = [RankedRecord(record=records[rid], score=0) for rid in ids if rid in records]
    available = {r.record.id for r in ranked}
    sid = str(uuid.uuid4())
    with _session_lock:
        _sessions[sid] = {"ranked": ranked, "last_query": request.last_query,
                          "active_compared_ids": [rid for rid in request.compared_ids if rid in available],
                          "updated_at": time.time()}
    if request.clarification_query:
        from app.agent.names import resolve_names
        if any(m.resolution.status in {"ambiguous", "not_found"}
               for m in resolve_names(request.clarification_query, list(records.values()))):
            run_search(SearchRequest(query=request.clarification_query, session_id=sid), catalog, settings=config, now=now)
    return {"session_id": sid, "record_ids": [r.record.id for r in ranked],
            "unavailable_ids": [rid for rid in ids if rid not in available]}
