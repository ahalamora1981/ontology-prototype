"""FastAPI REST API routes for Ontology Prototype V1."""

from __future__ import annotations

import asyncio
from typing import Any

from fastapi import APIRouter, Cookie, Depends, Header, HTTPException, Response
from pydantic import BaseModel, Field

from app.clients.decision_client import decision_client
from app.clients.embedding_client import embedding_client
from app.clients.llm_client import llm_client
from app.config import settings
from app.core.action_simulator import list_mock_dispatches, simulate_action
from app.core.auth import (
    COOKIE_NAME,
    TOKEN_TTL_SECONDS,
    is_pin_enabled,
    issue_token,
    require_pin_auth,
    verify_pin,
    verify_token,
)
from app.core.bi_pipeline import run_bi_ask
from app.core.db_engine import get_table_sample_rows
from app.core.domain_registry import domain_registry
from app.core.retriever import ontology_retriever
from app.core.root_cause_engine import run_root_cause
from app.models.schemas import (
    ActionSimulateRequest,
    AskRequest,
    AskResponse,
    RetrieveRequest,
    RootCauseRequest,
)

router = APIRouter(prefix="/api", tags=["ontology-bi"])


class PinVerifyRequest(BaseModel):
    pin: str = Field(..., min_length=1, max_length=128)


@router.get("/auth/status")
async def auth_status(
    x_ontobi_token: str | None = Header(default=None, alias="X-OntoBI-Token"),
    cookie_token: str | None = Cookie(default=None, alias=COOKIE_NAME),
) -> dict[str, Any]:
    enabled = is_pin_enabled()
    authenticated = (not enabled) or verify_token(x_ontobi_token or cookie_token)
    return {"pin_required": enabled, "authenticated": authenticated}


@router.post("/auth/verify-pin")
async def auth_verify_pin(req: PinVerifyRequest, response: Response) -> dict[str, Any]:
    if not verify_pin(req.pin):
        raise HTTPException(status_code=401, detail="PIN 码不正确，请重试")
    token = issue_token()
    response.set_cookie(
        key=COOKIE_NAME,
        value=token,
        max_age=TOKEN_TTL_SECONDS,
        httponly=True,
        samesite="lax",
    )
    return {"authenticated": True, "token": token}


@router.post("/auth/logout")
async def auth_logout(response: Response) -> dict[str, Any]:
    response.delete_cookie(key=COOKIE_NAME)
    return {"authenticated": False}


@router.get("/health")
async def health(deep: bool = False) -> dict[str, Any]:
    """Return service status, configured models, and optional live model pings."""
    base_info: dict[str, Any] = {
        "status": "ok",
        "pin_required": is_pin_enabled(),
        "models": {
            "llm": {"model": settings.llm_model, "configured": bool(settings.llm_api_key)},
            "decision": {"model": settings.decision_model, "configured": bool(settings.llm_api_key)},
            "embedding": {
                "model": settings.embedding_model,
                "dimensions": settings.embedding_dimensions,
                "configured": bool(settings.embedding_api_key),
            },
        },
        "domains": [d["id"] for d in domain_registry.list_domains()],
    }
    if deep:
        llm_res, dec_res, emb_res = await asyncio.gather(
            llm_client.ping(),
            decision_client.ping(),
            embedding_client.ping(),
        )
        base_info["live_checks"] = {
            "llm": llm_res,
            "decision": dec_res,
            "embedding": emb_res,
        }
    return base_info


@router.get("/domains", dependencies=[Depends(require_pin_auth)])
async def get_domains() -> dict[str, Any]:
    return {"domains": domain_registry.list_domains()}


@router.get("/domains/{domain_id}/ontology", dependencies=[Depends(require_pin_auth)])
async def get_domain_ontology(domain_id: str) -> dict[str, Any]:
    try:
        pack = domain_registry.get(domain_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return pack.to_full_ontology_dict()


@router.get("/domains/{domain_id}/tables/{table_name}/sample", dependencies=[Depends(require_pin_auth)])
async def get_table_sample(domain_id: str, table_name: str, limit: int = 5) -> dict[str, Any]:
    try:
        pack = domain_registry.get(domain_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    if table_name not in pack.table_counts:
        raise HTTPException(status_code=404, detail=f"Table {table_name} not in domain {domain_id}")
    rows = get_table_sample_rows(pack.db_path, table_name, limit=min(max(limit, 1), 20))
    return {"table": table_name, "row_count": pack.table_counts[table_name], "sample": rows}


@router.post("/domains/{domain_id}/retrieve", dependencies=[Depends(require_pin_auth)])
async def retrieve_ontology_concepts(domain_id: str, req: RetrieveRequest) -> dict[str, Any]:
    try:
        pack = domain_registry.get(domain_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    concepts, latency_ms = await ontology_retriever.retrieve(pack, req.query, top_k=req.top_k)
    return {
        "domain_id": domain_id,
        "query": req.query,
        "latency_ms": latency_ms,
        "concepts": [c.model_dump() for c in concepts],
    }


@router.post("/domains/{domain_id}/ask", response_model=AskResponse, dependencies=[Depends(require_pin_auth)])
async def ask_bi(domain_id: str, req: AskRequest) -> AskResponse:
    try:
        pack = domain_registry.get(domain_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return await run_bi_ask(
        pack=pack,
        question=req.question,
        ab_mode=req.ab_mode,
        session_id=req.session_id,
    )


@router.post("/domains/{domain_id}/root-cause", dependencies=[Depends(require_pin_auth)])
async def root_cause_analysis(domain_id: str, req: RootCauseRequest) -> dict[str, Any]:
    try:
        pack = domain_registry.get(domain_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return await run_root_cause(
        pack=pack,
        entity_type=req.entity_type,
        entity_id=req.entity_id,
        location_id=req.location_id,
    )


@router.post("/domains/{domain_id}/actions/simulate", dependencies=[Depends(require_pin_auth)])
async def simulate_domain_action(domain_id: str, req: ActionSimulateRequest) -> dict[str, Any]:
    try:
        pack = domain_registry.get(domain_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return simulate_action(
        pack=pack,
        action_id=req.action_id,
        params=req.params,
        commit_mock=req.commit_mock,
    )


@router.get("/dispatches", dependencies=[Depends(require_pin_auth)])
async def get_dispatches() -> dict[str, Any]:
    return {"dispatches": list_mock_dispatches()}
