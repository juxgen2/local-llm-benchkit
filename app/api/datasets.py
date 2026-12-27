"""Datasets, benchmarks and package endpoints (lot 02)."""

from typing import Any

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from starlette.datastructures import UploadFile
from starlette.formparsers import MultiPartException

from app.benchmarks.canonical import dataset_content_hash, package_hash
from app.benchmarks.parsing import COMMON_FIELDS, detect_format, parse_package
from app.benchmarks.validation import validate_package
from app.core.errors import ApiError
from app.db import get_sessionmaker
from app.db.models import Benchmark, BenchmarkVersion, Dataset, DatasetVersion
from app.services import datasets as svc

router = APIRouter(prefix="/api", tags=["datasets"])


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


def _validation_api_error(issues: list[dict[str, Any]]) -> ApiError:
    return ApiError(
        422,
        "validation_error",
        "Validation failed",
        field=issues[0]["path"] if issues else None,
        errors=issues,
    )


class DatasetCreate(BaseModel):
    slug: str
    description: str | None = None
    tags: list[str] = []
    provenance: dict[str, Any] | None = None
    cases: list[dict[str, Any]] = []


class DatasetUpdate(BaseModel):
    slug: str | None = None
    description: str | None = None
    tags: list[str] | None = None
    provenance: dict[str, Any] | None = None
    cases: list[dict[str, Any]] | None = None


class BenchmarkCreate(BaseModel):
    slug: str
    kind: str = "task"
    system_prompt: str = ""
    output_format: str = "text"
    output_schema: Any = None
    rules: list[dict[str, Any]] = []
    pass_threshold: float = 1.0
    description: str | None = None
    tags: list[str] = []
    provenance: dict[str, Any] | None = None
    dataset_version_id: str | None = None


class BenchmarkUpdate(BaseModel):
    slug: str | None = None
    kind: str | None = None
    system_prompt: str | None = None
    output_format: str | None = None
    output_schema: Any = None
    rules: list[dict[str, Any]] | None = None
    pass_threshold: float | None = None
    description: str | None = None
    tags: list[str] | None = None
    provenance: dict[str, Any] | None = None
    dataset_version_id: str | None = None


async def _optional_version(request: Request) -> Any:
    raw = await request.body()
    if not raw:
        return None
    import json

    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError:
        raise ApiError(422, "validation_error", "request body must be valid JSON") from None
    if not isinstance(parsed, dict):
        raise ApiError(422, "validation_error", "request body must be a JSON object")
    return parsed.get("version")


@router.get("/datasets")
async def list_datasets(request: Request) -> JSONResponse:
    limit, offset = _pagination(request)
    with _session(request) as session:
        total = session.scalar(select(func.count()).select_from(Dataset)) or 0
        datasets = session.scalars(
            select(Dataset).order_by(Dataset.created_at, Dataset.id).offset(offset).limit(limit)
        ).all()
        return JSONResponse(
            {
                "items": [svc.dataset_to_dict(session, d) for d in datasets],
                "total": total,
                "limit": limit,
                "offset": offset,
            }
        )


@router.post("/datasets", status_code=201)
async def create_dataset(request: Request, payload: DatasetCreate) -> JSONResponse:
    with _session(request) as session:
        dataset = svc.create_dataset(session, payload.model_dump())
        return JSONResponse(status_code=201, content=svc.dataset_to_dict(session, dataset))


@router.get("/datasets/{dataset_id}")
async def get_dataset(request: Request, dataset_id: str) -> JSONResponse:
    with _session(request) as session:
        return JSONResponse(svc.dataset_to_dict(session, svc.get_dataset(session, dataset_id)))


@router.patch("/datasets/{dataset_id}")
async def update_dataset(request: Request, dataset_id: str, payload: DatasetUpdate) -> JSONResponse:
    with _session(request) as session:
        dataset = svc.update_dataset(
            session,
            dataset_id,
            payload.model_dump(exclude_unset=True),
            max_cases=request.app.state.settings.max_cases,
        )
        return JSONResponse(svc.dataset_to_dict(session, dataset))


@router.post("/datasets/{dataset_id}/versions", status_code=201)
async def publish_dataset(request: Request, dataset_id: str) -> JSONResponse:
    version = await _optional_version(request)
    with _session(request) as session:
        published = svc.publish_dataset(
            session, dataset_id, version=version, max_cases=request.app.state.settings.max_cases
        )
        return JSONResponse(status_code=201, content=svc.dataset_version_to_dict(published))


@router.get("/datasets/{dataset_id}/versions")
async def list_dataset_versions(request: Request, dataset_id: str) -> JSONResponse:
    limit, offset = _pagination(request)
    with _session(request) as session:
        svc.get_dataset(session, dataset_id)
        versions = session.scalars(
            select(DatasetVersion)
            .where(DatasetVersion.dataset_id == dataset_id)
            .order_by(DatasetVersion.version)
            .offset(offset)
            .limit(limit)
        ).all()
        total = (
            session.scalar(
                select(func.count())
                .select_from(DatasetVersion)
                .where(DatasetVersion.dataset_id == dataset_id)
            )
            or 0
        )
        return JSONResponse(
            {
                "items": [svc.dataset_version_to_dict(v) for v in versions],
                "total": total,
                "limit": limit,
                "offset": offset,
            }
        )


@router.get("/datasets/{dataset_id}/versions/{version_number}")
async def get_dataset_version(
    request: Request, dataset_id: str, version_number: int
) -> JSONResponse:
    with _session(request) as session:
        svc.get_dataset(session, dataset_id)
        version = session.scalar(
            select(DatasetVersion).where(
                DatasetVersion.dataset_id == dataset_id, DatasetVersion.version == version_number
            )
        )
        if version is None:
            raise ApiError(404, "not_found", "Dataset version not found")
        return JSONResponse(
            svc.dataset_version_to_dict(version, svc.cases_for_dataset_version(session, version.id))
        )


@router.get("/benchmarks")
async def list_benchmarks(request: Request) -> JSONResponse:
    limit, offset = _pagination(request)
    with _session(request) as session:
        total = session.scalar(select(func.count()).select_from(Benchmark)) or 0
        benchmarks = session.scalars(
            select(Benchmark)
            .order_by(Benchmark.created_at, Benchmark.id)
            .offset(offset)
            .limit(limit)
        ).all()
        return JSONResponse(
            {
                "items": [svc.benchmark_to_dict(session, b) for b in benchmarks],
                "total": total,
                "limit": limit,
                "offset": offset,
            }
        )


@router.post("/benchmarks", status_code=201)
async def create_benchmark(request: Request, payload: BenchmarkCreate) -> JSONResponse:
    with _session(request) as session:
        benchmark = svc.create_benchmark(session, payload.model_dump())
        return JSONResponse(status_code=201, content=svc.benchmark_to_dict(session, benchmark))


@router.get("/benchmarks/{benchmark_id}")
async def get_benchmark(request: Request, benchmark_id: str) -> JSONResponse:
    with _session(request) as session:
        return JSONResponse(
            svc.benchmark_to_dict(session, svc.get_benchmark(session, benchmark_id))
        )


@router.patch("/benchmarks/{benchmark_id}")
async def update_benchmark(
    request: Request, benchmark_id: str, payload: BenchmarkUpdate
) -> JSONResponse:
    with _session(request) as session:
        benchmark = svc.update_benchmark(
            session, benchmark_id, payload.model_dump(exclude_unset=True)
        )
        return JSONResponse(svc.benchmark_to_dict(session, benchmark))


@router.post("/benchmarks/{benchmark_id}/versions", status_code=201)
async def publish_benchmark(request: Request, benchmark_id: str) -> JSONResponse:
    version = await _optional_version(request)
    with _session(request) as session:
        published = svc.publish_benchmark(
            session, benchmark_id, version=version, max_cases=request.app.state.settings.max_cases
        )
        return JSONResponse(status_code=201, content=svc.benchmark_version_to_dict(published))


@router.get("/benchmarks/{benchmark_id}/versions")
async def list_benchmark_versions(request: Request, benchmark_id: str) -> JSONResponse:
    limit, offset = _pagination(request)
    with _session(request) as session:
        svc.get_benchmark(session, benchmark_id)
        versions = session.scalars(
            select(BenchmarkVersion)
            .where(BenchmarkVersion.benchmark_id == benchmark_id)
            .order_by(BenchmarkVersion.version)
            .offset(offset)
            .limit(limit)
        ).all()
        total = (
            session.scalar(
                select(func.count())
                .select_from(BenchmarkVersion)
                .where(BenchmarkVersion.benchmark_id == benchmark_id)
            )
            or 0
        )
        return JSONResponse(
            {
                "items": [svc.benchmark_version_to_dict(v) for v in versions],
                "total": total,
                "limit": limit,
                "offset": offset,
            }
        )


def _too_large(max_bytes: int) -> ApiError:
    return ApiError(
        422,
        "package_too_large",
        f"package exceeds {max_bytes} bytes",
        field="file",
        errors=[
            {
                "path": "$",
                "code": "package_too_large",
                "message": f"package exceeds {max_bytes} bytes",
            }
        ],
    )


async def _read_upload(upload: UploadFile, max_bytes: int) -> bytes:
    """Read an upload in chunks, rejecting oversize before reading it whole."""
    chunks: list[bytes] = []
    total = 0
    while True:
        chunk = await upload.read(65536)
        if not chunk:
            break
        total += len(chunk)
        if total > max_bytes:
            raise _too_large(max_bytes)
        chunks.append(chunk)
    return b"".join(chunks)


async def _read_package_request(
    request: Request,
) -> tuple[dict[str, Any] | None, list[dict[str, Any]]]:
    settings = request.app.state.settings
    content_type = request.headers.get("content-type", "")
    if content_type.startswith("multipart/form-data"):
        try:
            # Enforce the package byte limit during multipart parsing,
            # before the upload is read into memory as a whole.
            form = await request.form(max_part_size=settings.max_package_bytes)
        except MultiPartException:
            raise _too_large(settings.max_package_bytes) from None
        upload = form.get("file")
        if not isinstance(upload, UploadFile):
            raise ApiError(
                422, "validation_error", "multipart import requires a 'file' field", field="file"
            )
        fmt = detect_format(upload.filename, upload.content_type)
        if fmt is None:
            raise ApiError(
                422,
                "validation_error",
                "cannot detect package format from file name or content type",
                field="file",
            )
        data = await _read_upload(upload, settings.max_package_bytes)
        common = {
            key: form[key] for key in COMMON_FIELDS if key in form and isinstance(form[key], str)
        }
        parsed = parse_package(data, fmt, max_bytes=settings.max_package_bytes, common=common)
        return parsed.package, [issue.to_dict() for issue in parsed.errors]
    if content_type.startswith("application/json"):
        length = request.headers.get("content-length")
        if length is not None:
            try:
                if int(length) > settings.max_package_bytes:
                    raise _too_large(settings.max_package_bytes)
            except ValueError:
                pass
        data = await request.body()
        if len(data) > settings.max_package_bytes:
            raise _too_large(settings.max_package_bytes)
        parsed = parse_package(data, "json", max_bytes=settings.max_package_bytes)
        return parsed.package, [issue.to_dict() for issue in parsed.errors]
    raise ApiError(
        422, "validation_error", "package import requires a JSON body or a multipart file upload"
    )


@router.post("/packages/validate")
async def validate_package_endpoint(request: Request) -> JSONResponse:
    package, parse_errors = await _read_package_request(request)
    if parse_errors:
        return JSONResponse(
            {"valid": False, "errors": parse_errors, "warnings": [], "summary": None}
        )
    result = validate_package(package, max_cases=request.app.state.settings.max_cases)
    summary = None
    if result.valid:
        summary = {
            "slug": package["slug"],
            "version": package["version"],
            "case_count": len(package["cases"]),
            "content_hash": dataset_content_hash(list(package["cases"])),
            "package_hash": package_hash(
                {**package, "pass_threshold": float(package["pass_threshold"])}
            ),
        }
    return JSONResponse(
        {
            "valid": result.valid,
            "errors": [issue.to_dict() for issue in result.errors],
            "warnings": [issue.to_dict() for issue in result.warnings],
            "summary": summary,
        }
    )


@router.post("/packages/import")
async def import_package_endpoint(request: Request) -> JSONResponse:
    package, parse_errors = await _read_package_request(request)
    if parse_errors:
        raise _validation_api_error(parse_errors)
    with _session(request) as session:
        published, status = svc.import_package(
            session, package, max_cases=request.app.state.settings.max_cases
        )
        return JSONResponse(status_code=status, content=svc.benchmark_version_to_dict(published))


@router.get("/packages/{version_id}")
async def export_package(request: Request, version_id: str) -> JSONResponse:
    with _session(request) as session:
        return JSONResponse(svc.export_package(session, version_id))
