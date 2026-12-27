"""Server-rendered pages."""

from pathlib import Path

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy import select, text

from app.db import get_sessionmaker
from app.db.models import (
    Benchmark,
    BenchmarkVersion,
    Dataset,
    DatasetVersion,
    Instance,
    Machine,
    Model,
    Server,
)
from app.services import datasets as dsvc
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


@router.get("/datasets", response_class=HTMLResponse)
async def datasets_page(request: Request) -> HTMLResponse:
    settings = request.app.state.settings
    with get_sessionmaker(request.app.state.engine)() as session:
        datasets = [
            dsvc.dataset_to_dict(session, d)
            for d in session.scalars(select(Dataset).order_by(Dataset.created_at, Dataset.id)).all()
        ]
        benchmarks = [
            dsvc.benchmark_to_dict(session, b)
            for b in session.scalars(
                select(Benchmark).order_by(Benchmark.created_at, Benchmark.id)
            ).all()
        ]
    return templates.TemplateResponse(
        request,
        "datasets.html",
        {
            "app_name": settings.app_name,
            "app_version": settings.app_version,
            "datasets": datasets,
            "benchmarks": benchmarks,
        },
    )


@router.get("/datasets/{dataset_id}", response_class=HTMLResponse)
async def dataset_editor(request: Request, dataset_id: str) -> HTMLResponse:
    settings = request.app.state.settings
    with get_sessionmaker(request.app.state.engine)() as session:
        dataset = dsvc.get_dataset(session, dataset_id)
        versions = session.scalars(
            select(DatasetVersion)
            .where(DatasetVersion.dataset_id == dataset.id)
            .order_by(DatasetVersion.version)
        ).all()
        data = dsvc.dataset_to_dict(session, dataset)
        data["versions"] = [dsvc.dataset_version_to_dict(v) for v in versions]
    return templates.TemplateResponse(
        request,
        "dataset_editor.html",
        {"app_name": settings.app_name, "app_version": settings.app_version, "dataset": data},
    )


@router.get("/benchmarks/{benchmark_id}", response_class=HTMLResponse)
async def benchmark_editor(request: Request, benchmark_id: str) -> HTMLResponse:
    settings = request.app.state.settings
    with get_sessionmaker(request.app.state.engine)() as session:
        benchmark = dsvc.get_benchmark(session, benchmark_id)
        versions = session.scalars(
            select(BenchmarkVersion)
            .where(BenchmarkVersion.benchmark_id == benchmark.id)
            .order_by(BenchmarkVersion.version)
        ).all()
        dataset_versions = session.scalars(
            select(DatasetVersion).order_by(DatasetVersion.version, DatasetVersion.id)
        ).all()
        data = dsvc.benchmark_to_dict(session, benchmark)
        data["versions"] = [dsvc.benchmark_version_to_dict(v) for v in versions]
        data["dataset_versions"] = [
            {"id": v.id, "version": v.version, "case_count": v.case_count} for v in dataset_versions
        ]
    return templates.TemplateResponse(
        request,
        "benchmark_editor.html",
        {"app_name": settings.app_name, "app_version": settings.app_version, "benchmark": data},
    )
