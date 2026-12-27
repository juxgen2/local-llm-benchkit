"""Server-rendered pages."""

from pathlib import Path

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy import select, text

from app.db import get_sessionmaker
from app.db.models import Instance, Machine, Model, Server
from app.services import inventory as svc

router = APIRouter(tags=["pages"])

templates = Jinja2Templates(directory=Path(__file__).parent / "templates")


def _database_ok(request: Request) -> bool:
    engine = getattr(request.app.state, "engine", None)
    if engine is None:
        return False
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        return True
    except Exception:
        return False


@router.get("/", response_class=HTMLResponse)
async def home(request: Request) -> HTMLResponse:
    settings = request.app.state.settings
    return templates.TemplateResponse(
        request,
        "home.html",
        {
            "app_name": settings.app_name,
            "app_version": settings.app_version,
            "database_ok": _database_ok(request),
            "host": settings.host,
            "port": settings.port,
            "data_dir": str(settings.data_path),
        },
    )


@router.get("/servers", response_class=HTMLResponse)
async def servers_page(request: Request) -> HTMLResponse:
    settings = request.app.state.settings
    with get_sessionmaker(request.app.state.engine)() as session:
        machines = session.scalars(
            select(Machine).order_by(Machine.resource_group, Machine.id)
        ).all()
        grouped: list[dict] = []
        for machine in machines:
            machine_servers = []
            for server in session.scalars(
                select(Server).where(Server.machine_id == machine.id).order_by(Server.id)
            ).all():
                models = []
                for model in session.scalars(
                    select(Model)
                    .where(Model.server_id == server.id)
                    .order_by(Model.model_key, Model.variant_key)
                ).all():
                    instances = session.scalars(
                        select(Instance)
                        .where(Instance.model_id == model.id, Instance.active.is_(True))
                        .order_by(Instance.remote_id)
                    ).all()
                    models.append(svc.model_to_dict(model, instances))
                machine_servers.append({**svc.server_to_dict(server), "models": models})
            grouped.append({"machine": svc.machine_to_dict(machine), "servers": machine_servers})
    return templates.TemplateResponse(
        request,
        "servers.html",
        {
            "app_name": settings.app_name,
            "app_version": settings.app_version,
            "groups": grouped,
        },
    )
