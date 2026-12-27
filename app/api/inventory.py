"""Machines, servers and model inventory routes (spec 9.3)."""

from typing import Any

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.errors import ApiError
from app.core.secrets import resolve_secret_ref
from app.db import get_sessionmaker
from app.db.models import Instance, Machine, Model, Server
from app.services import inventory as svc

router = APIRouter(prefix="/api", tags=["inventory"])


class MachineCreate(BaseModel):
    label: str = Field(min_length=1)
    chip: str | None = None
    ram_gib: int | None = Field(default=None, ge=1)
    os: str | None = None
    resource_group: str = Field(min_length=1)


class MachineUpdate(BaseModel):
    label: str | None = None
    chip: str | None = None
    ram_gib: int | None = Field(default=None, ge=1)
    os: str | None = None
    resource_group: str | None = None
    archived: bool | None = None
    confirm_new_identity: bool = False


class ServerCreate(BaseModel):
    machine_id: str
    label: str = Field(min_length=1)
    base_url: str = Field(min_length=1)
    secret_ref: str | None = None
    enabled: bool = True


class ServerUpdate(BaseModel):
    label: str | None = None
    base_url: str | None = None
    secret_ref: str | None = None
    enabled: bool | None = None
    machine_id: str | None = None


class DefaultsUpdate(BaseModel):
    model_ids: list[str] = []
    visible_model_ids: list[str] | None = None


def _session(request: Request) -> Session:
    return get_sessionmaker(request.app.state.engine)()


def _pagination(request: Request) -> tuple[int, int]:
    def _int_param(name: str, default: int) -> int:
        try:
            return int(request.query_params.get(name, default))
        except (TypeError, ValueError):
            return default

    limit = max(1, min(200, _int_param("limit", 50)))
    offset = max(0, _int_param("offset", 0))
    return limit, offset


def _get_machine(session: Session, machine_id: str) -> Machine:
    machine = session.get(Machine, machine_id)
    if machine is None:
        raise ApiError(404, "not_found", "Machine not found")
    return machine


def _get_server(session: Session, server_id: str) -> Server:
    server = session.get(Server, server_id)
    if server is None:
        raise ApiError(404, "not_found", "Server not found")
    return server


def _upstream_kwargs(request: Request) -> dict[str, Any]:
    return {
        "transport": getattr(request.app.state, "lmstudio_transport", None),
        "resolver": getattr(request.app.state, "lmstudio_resolver", None),
        "allow_private_networks": request.app.state.settings.allow_private_networks,
        "secret_resolver": getattr(request.app.state, "secret_resolver", resolve_secret_ref),
    }


@router.get("/machines")
async def list_machines(request: Request) -> JSONResponse:
    limit, offset = _pagination(request)
    with _session(request) as session:
        total = session.scalar(select(func.count()).select_from(Machine)) or 0
        machines = session.scalars(
            select(Machine).order_by(Machine.created_at, Machine.id).offset(offset).limit(limit)
        ).all()
        return JSONResponse(
            {
                "items": [svc.machine_to_dict(m) for m in machines],
                "total": total,
                "limit": limit,
                "offset": offset,
            }
        )


@router.post("/machines", status_code=201)
async def create_machine(request: Request, payload: MachineCreate) -> JSONResponse:
    with _session(request) as session:
        machine = Machine(**payload.model_dump())
        session.add(machine)
        session.commit()
        return JSONResponse(status_code=201, content=svc.machine_to_dict(machine))


@router.patch("/machines/{machine_id}")
async def update_machine(request: Request, machine_id: str, payload: MachineUpdate) -> JSONResponse:
    with _session(request) as session:
        machine = _get_machine(session, machine_id)
        data = payload.model_dump(exclude_unset=True, exclude={"confirm_new_identity"})
        if "resource_group" in data and data["resource_group"] != machine.resource_group:
            if not payload.confirm_new_identity:
                raise ApiError(
                    409,
                    "identity_change_requires_confirmation",
                    "Changing resource_group requires confirm_new_identity",
                    field="resource_group",
                )
        if "archived" in data:
            from datetime import UTC, datetime

            machine.archived_at = datetime.now(UTC) if data.pop("archived") else None
        for key, value in data.items():
            setattr(machine, key, value)
        session.commit()
        return JSONResponse(svc.machine_to_dict(machine))


@router.get("/servers")
async def list_servers(request: Request) -> JSONResponse:
    limit, offset = _pagination(request)
    with _session(request) as session:
        total = session.scalar(select(func.count()).select_from(Server)) or 0
        servers = session.scalars(
            select(Server).order_by(Server.created_at, Server.id).offset(offset).limit(limit)
        ).all()
        return JSONResponse(
            {
                "items": [svc.server_to_dict(s) for s in servers],
                "total": total,
                "limit": limit,
                "offset": offset,
            }
        )


@router.post("/servers", status_code=201)
async def create_server(request: Request, payload: ServerCreate) -> JSONResponse:
    with _session(request) as session:
        _get_machine(session, payload.machine_id)
        base_url = svc.validate_server_url(
            payload.base_url,
            allow_private_networks=request.app.state.settings.allow_private_networks,
        )
        if session.scalar(select(Server).where(Server.base_url == base_url)) is not None:
            raise ApiError(
                409,
                "duplicate_server_url",
                "A server with this URL already exists",
                field="base_url",
            )
        server = Server(
            machine_id=payload.machine_id,
            label=payload.label,
            base_url=base_url,
            secret_ref=payload.secret_ref,
            enabled=payload.enabled,
        )
        session.add(server)
        session.commit()
        return JSONResponse(status_code=201, content=svc.server_to_dict(server))


@router.patch("/servers/{server_id}")
async def update_server(request: Request, server_id: str, payload: ServerUpdate) -> JSONResponse:
    with _session(request) as session:
        server = _get_server(session, server_id)
        data = payload.model_dump(exclude_unset=True)
        if data.get("machine_id"):
            _get_machine(session, data["machine_id"])
        if data.get("base_url"):
            normalized = svc.validate_server_url(
                data["base_url"],
                allow_private_networks=request.app.state.settings.allow_private_networks,
            )
            other = session.scalar(
                select(Server).where(Server.base_url == normalized, Server.id != server.id)
            )
            if other is not None:
                raise ApiError(
                    409,
                    "duplicate_server_url",
                    "A server with this URL already exists",
                    field="base_url",
                )
            data["base_url"] = normalized
        for key, value in data.items():
            setattr(server, key, value)
        session.commit()
        return JSONResponse(svc.server_to_dict(server))


@router.post("/servers/{server_id}/test")
async def test_server(request: Request, server_id: str) -> JSONResponse:
    with _session(request) as session:
        server = _get_server(session, server_id)
        result = await svc.test_server(session, server, **_upstream_kwargs(request))
    return JSONResponse(result)


@router.post("/servers/{server_id}/sync")
async def sync_server(request: Request, server_id: str) -> JSONResponse:
    with _session(request) as session:
        server = _get_server(session, server_id)
        result = await svc.sync_server(session, server, **_upstream_kwargs(request))
    return JSONResponse(result)


@router.get("/servers/{server_id}/models")
async def list_models(request: Request, server_id: str) -> JSONResponse:
    limit, offset = _pagination(request)
    with _session(request) as session:
        _get_server(session, server_id)
        query = select(Model).where(Model.server_id == server_id)
        if request.query_params.get("available_only") == "true":
            query = query.where(Model.available.is_(True))
        total = session.scalar(select(func.count()).select_from(query.subquery())) or 0
        models = session.scalars(
            query.order_by(Model.model_key, Model.variant_key).offset(offset).limit(limit)
        ).all()
        items = []
        for model in models:
            instances = session.scalars(
                select(Instance).where(Instance.model_id == model.id).order_by(Instance.remote_id)
            ).all()
            items.append(svc.model_to_dict(model, instances))
    return JSONResponse({"items": items, "total": total, "limit": limit, "offset": offset})


@router.put("/servers/{server_id}/defaults")
async def set_defaults(request: Request, server_id: str, payload: DefaultsUpdate) -> JSONResponse:
    with _session(request) as session:
        server = _get_server(session, server_id)
        models = svc.set_defaults(
            session,
            server,
            model_ids=payload.model_ids,
            visible_model_ids=payload.visible_model_ids,
        )
    return JSONResponse({"items": [svc.model_to_dict(m) for m in models]})
