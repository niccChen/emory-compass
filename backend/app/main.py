from __future__ import annotations

from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from app.agent.pipeline import run_search
from app.agent.runtime import AssetError
from app.models import OpportunityRecord, SearchRequest, SearchResponse
from app.services.catalog import CatalogRepository, load_catalog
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
    return load_catalog(str(config.catalog_path()))


@app.get("/api/health")
def health(catalog: CatalogRepository = Depends(get_catalog)) -> dict:
    return {"status": "ok", "catalog_records": len(catalog.list_all()), "mode": "source-grounded"}


@app.get("/api/catalog", response_model=list[OpportunityRecord])
def catalog_records(catalog: CatalogRepository = Depends(get_catalog)) -> list[OpportunityRecord]:
    return catalog.list_all()


@app.post("/api/search", response_model=SearchResponse)
def search(request: SearchRequest, catalog: CatalogRepository = Depends(get_catalog),
           config: Settings = Depends(get_settings)) -> SearchResponse:
    try:
        return run_search(request, catalog, settings=config)
    except AssetError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
