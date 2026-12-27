"""Dataset / benchmark drafts, versions, package import and export (lot 02).

Sync service functions on a SQLAlchemy session, following the inventory
service pattern. Published versions are immutable: drafts are edited with
PATCH, publication always creates a new version row. Imports never
overwrite an existing draft and run in a single transaction.
"""

from datetime import datetime
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.benchmarks.canonical import (
    EVALUATOR_VERSION,
    benchmark_content_hash,
    dataset_content_hash,
    package_hash,
)
from app.benchmarks.validation import (
    SLUG_RE,
    ValidationResult,
    validate_cases,
    validate_package,
)
from app.core.errors import ApiError
from app.db.models import (
    Benchmark,
    BenchmarkVersion,
    Case,
    Dataset,
    DatasetVersion,
)


def _iso(value: datetime | None) -> str | None:
    return value.isoformat() if value is not None else None


def _validation_error(result: ValidationResult) -> ApiError:
    return ApiError(
        422,
        "validation_error",
        "Validation failed",
        field=result.errors[0].path if result.errors else None,
        errors=[issue.to_dict() for issue in result.errors],
    )


def _conflict(code: str, message: str) -> ApiError:
    return ApiError(409, code, message)


def dataset_to_dict(session: Session, dataset: Dataset) -> dict[str, Any]:
    latest = session.scalar(
        select(func.max(DatasetVersion.version)).where(DatasetVersion.dataset_id == dataset.id)
    )
    count = (
        session.scalar(
            select(func.count())
            .select_from(DatasetVersion)
            .where(DatasetVersion.dataset_id == dataset.id)
        )
        or 0
    )
    return {
        "id": dataset.id,
        "slug": dataset.slug,
        "description": dataset.description,
        "tags": list(dataset.tags_json or []),
        "provenance": dataset.provenance_json,
        "draft_cases": list(dataset.draft_cases_json or []),
        "draft_case_count": len(dataset.draft_cases_json or []),
        "latest_version": latest,
        "version_count": count,
        "created_at": _iso(dataset.created_at),
        "updated_at": _iso(dataset.updated_at),
    }


def benchmark_to_dict(session: Session, benchmark: Benchmark) -> dict[str, Any]:
    latest = session.scalar(
        select(func.max(BenchmarkVersion.version)).where(
            BenchmarkVersion.benchmark_id == benchmark.id
        )
    )
    count = (
        session.scalar(
            select(func.count())
            .select_from(BenchmarkVersion)
            .where(BenchmarkVersion.benchmark_id == benchmark.id)
        )
        or 0
    )
    return {
        "id": benchmark.id,
        "slug": benchmark.slug,
        "kind": benchmark.kind,
        "system_prompt": benchmark.system_prompt,
        "output_format": benchmark.output_format,
        "output_schema": benchmark.output_schema_json,
        "rules": list(benchmark.rules_json or []),
        "pass_threshold": benchmark.pass_threshold,
        "description": benchmark.description,
        "tags": list(benchmark.tags_json or []),
        "provenance": benchmark.provenance_json,
        "dataset_version_id": benchmark.dataset_version_id,
        "latest_version": latest,
        "version_count": count,
        "created_at": _iso(benchmark.created_at),
        "updated_at": _iso(benchmark.updated_at),
    }


def dataset_version_to_dict(
    version: DatasetVersion, cases: list[Case] | None = None
) -> dict[str, Any]:
    data: dict[str, Any] = {
        "id": version.id,
        "dataset_id": version.dataset_id,
        "version": version.version,
        "content_hash": version.content_hash,
        "case_count": version.case_count,
        "description": version.description,
        "tags": list(version.tags_json or []),
        "provenance": version.provenance_json,
        "created_at": _iso(version.created_at),
    }
    if cases is not None:
        data["cases"] = [
            {"id": case.external_id, "input": case.input, "expected": case.expected_json}
            for case in cases
        ]
    return data


def benchmark_version_to_dict(version: BenchmarkVersion) -> dict[str, Any]:
    return {
        "id": version.id,
        "benchmark_id": version.benchmark_id,
        "version": version.version,
        "dataset_version_id": version.dataset_version_id,
        "content_hash": version.content_hash,
        "package_hash": version.package_hash,
        "evaluator_version": version.evaluator_version,
        "kind": version.kind,
        "system_prompt": version.system_prompt,
        "output_format": version.output_format,
        "output_schema": version.output_schema_json,
        "rules": list(version.rules_json or []),
        "pass_threshold": version.pass_threshold,
        "description": version.description,
        "tags": list(version.tags_json or []),
        "provenance": version.provenance_json,
        "created_at": _iso(version.created_at),
    }


def get_dataset(session: Session, dataset_id: str) -> Dataset:
    dataset = session.get(Dataset, dataset_id)
    if dataset is None:
        raise ApiError(404, "not_found", "Dataset not found")
    return dataset


def get_benchmark(session: Session, benchmark_id: str) -> Benchmark:
    benchmark = session.get(Benchmark, benchmark_id)
    if benchmark is None:
        raise ApiError(404, "not_found", "Benchmark not found")
    return benchmark


def get_dataset_version(session: Session, version_id: str) -> DatasetVersion:
    version = session.get(DatasetVersion, version_id)
    if version is None:
        raise ApiError(404, "not_found", "Dataset version not found")
    return version


def get_benchmark_version(session: Session, version_id: str) -> BenchmarkVersion:
    version = session.get(BenchmarkVersion, version_id)
    if version is None:
        raise ApiError(404, "not_found", "Benchmark version not found")
    return version


def _check_slug(slug: Any) -> None:
    if not isinstance(slug, str) or not SLUG_RE.match(slug):
        raise ApiError(
            422,
            "validation_error",
            "slug must match [a-z0-9-]+",
            field="slug",
            errors=[
                {"path": "slug", "code": "invalid_slug", "message": "slug must match [a-z0-9-]+"}
            ],
        )


def _next_version(session: Session, model: Any, parent_id: str) -> int:
    column = "dataset_id" if model is DatasetVersion else "benchmark_id"
    current = session.scalar(
        select(func.max(model.version)).where(getattr(model, column) == parent_id)
    )
    return (current or 0) + 1


def _slug_in_use(session: Session, model: Any, slug: str, exclude_id: str | None = None) -> bool:
    stmt = select(func.count()).select_from(model).where(model.slug == slug)
    if exclude_id:
        stmt = stmt.where(model.id != exclude_id)
    return bool(session.scalar(stmt))


def _check_slug_rename(
    session: Session, model: Any, entity: Any, slug: str, version_model: Any
) -> None:
    if slug == entity.slug:
        return
    _check_slug(slug)
    if _slug_in_use(session, model, slug, exclude_id=entity.id):
        raise _conflict("slug_conflict", f"slug already in use: {slug}")
    parent = "dataset_id" if version_model is DatasetVersion else "benchmark_id"
    if session.scalar(
        select(func.count())
        .select_from(version_model)
        .where(getattr(version_model, parent) == entity.id)
    ):
        raise _conflict(
            "slug_conflict", "slug cannot be changed after a version has been published"
        )


def create_dataset(session: Session, data: dict[str, Any]) -> Dataset:
    _check_slug(data.get("slug"))
    cases = data.get("cases", [])
    result = validate_cases(cases)
    if not result.valid:
        raise _validation_error(result)
    if _slug_in_use(session, Dataset, data["slug"]):
        raise _conflict("slug_conflict", f"slug already in use: {data['slug']}") from None
    dataset = Dataset(
        slug=data["slug"],
        description=data.get("description"),
        tags_json=list(data.get("tags") or []),
        provenance_json=data.get("provenance"),
        draft_cases_json=list(cases),
    )
    session.add(dataset)
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        raise _conflict("slug_conflict", f"slug already in use: {data['slug']}") from None
    return dataset


def update_dataset(
    session: Session, dataset_id: str, data: dict[str, Any], *, max_cases: int = 10_000
) -> Dataset:
    dataset = get_dataset(session, dataset_id)
    if "slug" in data:
        _check_slug_rename(session, Dataset, dataset, data["slug"], DatasetVersion)
        dataset.slug = data["slug"]
    if "description" in data:
        dataset.description = data["description"]
    if "tags" in data:
        dataset.tags_json = list(data["tags"] or [])
    if "provenance" in data:
        dataset.provenance_json = data["provenance"]
    if "cases" in data:
        result = validate_cases(data["cases"], max_cases=max_cases)
        if not result.valid:
            raise _validation_error(result)
        dataset.draft_cases_json = list(data["cases"])
    session.commit()
    return dataset


def create_benchmark(session: Session, data: dict[str, Any]) -> Benchmark:
    _check_slug(data.get("slug"))
    if (
        data.get("dataset_version_id") is not None
        and session.get(DatasetVersion, data["dataset_version_id"]) is None
    ):
        raise ApiError(404, "not_found", "Dataset version not found")
    if _slug_in_use(session, Benchmark, data["slug"]):
        raise _conflict("slug_conflict", f"slug already in use: {data['slug']}") from None
    benchmark = Benchmark(
        slug=data["slug"],
        kind=data.get("kind", "task"),
        system_prompt=data.get("system_prompt", ""),
        output_format=data.get("output_format", "text"),
        output_schema_json=data.get("output_schema"),
        rules_json=list(data.get("rules") or []),
        pass_threshold=float(data.get("pass_threshold", 1.0)),
        description=data.get("description"),
        tags_json=list(data.get("tags") or []),
        provenance_json=data.get("provenance"),
        dataset_version_id=data.get("dataset_version_id"),
    )
    session.add(benchmark)
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        raise _conflict("slug_conflict", f"slug already in use: {data['slug']}") from None
    return benchmark


def update_benchmark(session: Session, benchmark_id: str, data: dict[str, Any]) -> Benchmark:
    benchmark = get_benchmark(session, benchmark_id)
    if "slug" in data:
        _check_slug_rename(session, Benchmark, benchmark, data["slug"], BenchmarkVersion)
        benchmark.slug = data["slug"]
    for key in ("kind", "system_prompt", "output_format", "description"):
        if key in data:
            setattr(benchmark, key, data[key])
    if "output_schema" in data:
        benchmark.output_schema_json = data["output_schema"]
    if "rules" in data:
        benchmark.rules_json = list(data["rules"] or [])
    if "pass_threshold" in data:
        benchmark.pass_threshold = float(data["pass_threshold"])
    if "tags" in data:
        benchmark.tags_json = list(data["tags"] or [])
    if "provenance" in data:
        benchmark.provenance_json = data["provenance"]
    if "dataset_version_id" in data:
        if (
            data["dataset_version_id"] is not None
            and session.get(DatasetVersion, data["dataset_version_id"]) is None
        ):
            raise ApiError(404, "not_found", "Dataset version not found")
        benchmark.dataset_version_id = data["dataset_version_id"]
    session.commit()
    return benchmark


def cases_for_dataset_version(session: Session, dataset_version_id: str) -> list[Case]:
    return session.scalars(
        select(Case).where(Case.dataset_version_id == dataset_version_id).order_by(Case.position)
    ).all()


def _cases_to_dicts(cases: list[Case]) -> list[dict[str, Any]]:
    return [
        {"id": case.external_id, "input": case.input, "expected": case.expected_json}
        for case in cases
    ]


def _add_cases(
    session: Session, dataset_version: DatasetVersion, cases: list[dict[str, Any]]
) -> None:
    for position, case in enumerate(cases):
        session.add(
            Case(
                dataset_version_id=dataset_version.id,
                external_id=case["id"],
                position=position,
                input=case["input"],
                expected_json=case["expected"],
            )
        )


def _check_version_number(version: Any) -> int:
    if isinstance(version, bool) or not isinstance(version, int) or version < 1:
        raise ApiError(
            422,
            "validation_error",
            "version must be a positive integer",
            field="version",
            errors=[
                {
                    "path": "version",
                    "code": "invalid_version",
                    "message": "version must be a positive integer",
                }
            ],
        )
    return version


def publish_dataset(
    session: Session, dataset_id: str, *, version: Any = None, max_cases: int = 10_000
) -> DatasetVersion:
    dataset = get_dataset(session, dataset_id)
    cases = list(dataset.draft_cases_json or [])
    result = validate_cases(cases, max_cases=max_cases)
    if not result.valid:
        raise _validation_error(result)
    content_hash = dataset_content_hash(cases)
    if session.scalar(
        select(func.count())
        .select_from(DatasetVersion)
        .where(DatasetVersion.dataset_id == dataset.id, DatasetVersion.content_hash == content_hash)
    ):
        raise _conflict(
            "duplicate_content",
            "this content is already published; change the draft before publishing again",
        )
    number = (
        _check_version_number(version)
        if version is not None
        else _next_version(session, DatasetVersion, dataset.id)
    )
    if session.scalar(
        select(func.count())
        .select_from(DatasetVersion)
        .where(DatasetVersion.dataset_id == dataset.id, DatasetVersion.version == number)
    ):
        raise _conflict("version_conflict", f"dataset version {number} already exists")
    published = DatasetVersion(
        dataset_id=dataset.id,
        version=number,
        content_hash=content_hash,
        case_count=len(cases),
        description=dataset.description,
        tags_json=list(dataset.tags_json or []),
        provenance_json=dataset.provenance_json,
    )
    session.add(published)
    try:
        session.flush()
        _add_cases(session, published, cases)
        session.commit()
    except IntegrityError:
        session.rollback()
        raise _conflict(
            "duplicate_content", "a version with this content or number already exists"
        ) from None
    return published


def _benchmark_package(
    benchmark: Benchmark, cases: list[dict[str, Any]], version_number: int
) -> dict[str, Any]:
    package: dict[str, Any] = {
        "schema_version": 1,
        "slug": benchmark.slug,
        "version": version_number,
        "kind": benchmark.kind,
        "system_prompt": benchmark.system_prompt,
        "output_format": benchmark.output_format,
        "pass_threshold": float(benchmark.pass_threshold),
        "rules": list(benchmark.rules_json or []),
        "cases": cases,
    }
    if benchmark.output_schema_json is not None:
        package["output_schema"] = benchmark.output_schema_json
    if benchmark.description is not None:
        package["description"] = benchmark.description
    if benchmark.tags_json:
        package["tags"] = list(benchmark.tags_json)
    if benchmark.provenance_json is not None:
        package["provenance"] = benchmark.provenance_json
    return package


def publish_benchmark(
    session: Session, benchmark_id: str, *, version: Any = None, max_cases: int = 10_000
) -> BenchmarkVersion:
    benchmark = get_benchmark(session, benchmark_id)
    if not benchmark.dataset_version_id:
        raise ApiError(
            422,
            "validation_error",
            "benchmark draft is not pinned to a dataset version",
            field="dataset_version_id",
            errors=[
                {
                    "path": "dataset_version_id",
                    "code": "missing_field",
                    "message": "pin the draft to a dataset version before publishing",
                }
            ],
        )
    dataset_version = get_dataset_version(session, benchmark.dataset_version_id)
    number = (
        _check_version_number(version)
        if version is not None
        else _next_version(session, BenchmarkVersion, benchmark.id)
    )
    package = _benchmark_package(
        benchmark, _cases_to_dicts(cases_for_dataset_version(session, dataset_version.id)), number
    )
    result = validate_package(package, max_cases=max_cases)
    if not result.valid:
        raise _validation_error(result)
    content_hash = benchmark_content_hash(
        system_prompt=benchmark.system_prompt,
        output_format=benchmark.output_format,
        pass_threshold=float(benchmark.pass_threshold),
        rules=list(benchmark.rules_json or []),
        output_schema=benchmark.output_schema_json,
        dataset_content_hash_value=dataset_version.content_hash,
    )
    if session.scalar(
        select(func.count())
        .select_from(BenchmarkVersion)
        .where(
            BenchmarkVersion.benchmark_id == benchmark.id,
            BenchmarkVersion.content_hash == content_hash,
        )
    ):
        raise _conflict(
            "duplicate_content",
            "this content is already published; change the draft before publishing again",
        )
    if session.scalar(
        select(func.count())
        .select_from(BenchmarkVersion)
        .where(BenchmarkVersion.benchmark_id == benchmark.id, BenchmarkVersion.version == number)
    ):
        raise _conflict("version_conflict", f"benchmark version {number} already exists")
    published = BenchmarkVersion(
        benchmark_id=benchmark.id,
        version=number,
        dataset_version_id=dataset_version.id,
        content_hash=content_hash,
        package_hash=package_hash(package),
        evaluator_version=EVALUATOR_VERSION,
        kind=benchmark.kind,
        system_prompt=benchmark.system_prompt,
        output_format=benchmark.output_format,
        output_schema_json=benchmark.output_schema_json,
        rules_json=list(benchmark.rules_json or []),
        pass_threshold=float(benchmark.pass_threshold),
        description=benchmark.description,
        tags_json=list(benchmark.tags_json or []),
        provenance_json=benchmark.provenance_json,
    )
    session.add(published)
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        raise _conflict(
            "duplicate_content", "a version with this content or number already exists"
        ) from None
    return published


def _normalize_package(package: dict[str, Any]) -> dict[str, Any]:
    """Normalise hash-relevant scalars so stored floats round-trip."""
    normalized = dict(package)
    if "pass_threshold" in normalized:
        normalized["pass_threshold"] = float(normalized["pass_threshold"])
    return normalized


def _import_once(
    session: Session, package: dict[str, Any], *, max_cases: int
) -> tuple[BenchmarkVersion, int]:
    result = validate_package(package, max_cases=max_cases)
    if not result.valid:
        raise _validation_error(result)
    package = _normalize_package(package)
    cases = list(package["cases"])
    dataset_hash = dataset_content_hash(cases)
    benchmark_hash = benchmark_content_hash(
        system_prompt=package["system_prompt"],
        output_format=package["output_format"],
        pass_threshold=float(package["pass_threshold"]),
        rules=list(package["rules"]),
        output_schema=package.get("output_schema"),
        dataset_content_hash_value=dataset_hash,
    )
    pkg_hash = package_hash(package)

    dataset = session.scalar(select(Dataset).where(Dataset.slug == package["slug"]))
    if dataset is None:
        dataset = Dataset(
            slug=package["slug"],
            description=package.get("description"),
            tags_json=list(package.get("tags") or []),
            provenance_json=package.get("provenance"),
            draft_cases_json=list(cases),
        )
        session.add(dataset)
        session.flush()

    dataset_version = session.scalar(
        select(DatasetVersion).where(
            DatasetVersion.dataset_id == dataset.id, DatasetVersion.version == package["version"]
        )
    )
    if dataset_version is not None and dataset_version.content_hash != dataset_hash:
        raise _conflict(
            "version_conflict",
            f"dataset version {package['version']} already exists with different content",
        )
    if dataset_version is None:
        dataset_version = session.scalar(
            select(DatasetVersion).where(
                DatasetVersion.dataset_id == dataset.id, DatasetVersion.content_hash == dataset_hash
            )
        )
    if dataset_version is None:
        dataset_version = DatasetVersion(
            dataset_id=dataset.id,
            version=package["version"],
            content_hash=dataset_hash,
            case_count=len(cases),
            description=package.get("description"),
            tags_json=list(package.get("tags") or []),
            provenance_json=package.get("provenance"),
        )
        session.add(dataset_version)
        session.flush()
        _add_cases(session, dataset_version, cases)

    benchmark = session.scalar(select(Benchmark).where(Benchmark.slug == package["slug"]))
    if benchmark is None:
        benchmark = Benchmark(
            slug=package["slug"],
            kind=package.get("kind", "task"),
            system_prompt=package["system_prompt"],
            output_format=package["output_format"],
            output_schema_json=package.get("output_schema"),
            rules_json=list(package["rules"]),
            pass_threshold=float(package["pass_threshold"]),
            description=package.get("description"),
            tags_json=list(package.get("tags") or []),
            provenance_json=package.get("provenance"),
            dataset_version_id=dataset_version.id,
        )
        session.add(benchmark)
        session.flush()

    existing = session.scalar(
        select(BenchmarkVersion).where(
            BenchmarkVersion.benchmark_id == benchmark.id,
            BenchmarkVersion.version == package["version"],
        )
    )
    if existing is not None:
        if existing.package_hash != pkg_hash:
            raise _conflict(
                "version_conflict",
                f"version {package['version']} already exists with different content",
            )
        session.rollback()
        return existing, 200
    if session.scalar(
        select(func.count())
        .select_from(BenchmarkVersion)
        .where(
            BenchmarkVersion.benchmark_id == benchmark.id,
            BenchmarkVersion.content_hash == benchmark_hash,
        )
    ):
        raise _conflict(
            "duplicate_content", "this content is already published under another version"
        )
    published = BenchmarkVersion(
        benchmark_id=benchmark.id,
        version=package["version"],
        dataset_version_id=dataset_version.id,
        content_hash=benchmark_hash,
        package_hash=pkg_hash,
        evaluator_version=EVALUATOR_VERSION,
        kind=package.get("kind", "task"),
        system_prompt=package["system_prompt"],
        output_format=package["output_format"],
        output_schema_json=package.get("output_schema"),
        rules_json=list(package["rules"]),
        pass_threshold=float(package["pass_threshold"]),
        description=package.get("description"),
        tags_json=list(package.get("tags") or []),
        provenance_json=package.get("provenance"),
    )
    session.add(published)
    session.commit()
    return published, 201


def import_package(
    session: Session, package: dict[str, Any], *, max_cases: int = 10_000
) -> tuple[BenchmarkVersion, int]:
    """Import a validated package in one transaction.

    Retried once after an IntegrityError so concurrent imports of the same
    package resolve through the idempotency/conflict checks above instead
    of surfacing a database error.
    """
    try:
        return _import_once(session, package, max_cases=max_cases)
    except IntegrityError:
        session.rollback()
        session.expunge_all()
        return _import_once(session, package, max_cases=max_cases)


def export_package(session: Session, benchmark_version_id: str) -> dict[str, Any]:
    version = get_benchmark_version(session, benchmark_version_id)
    benchmark = session.get(Benchmark, version.benchmark_id)
    package: dict[str, Any] = {
        "schema_version": 1,
        "slug": benchmark.slug if benchmark is not None else "",
        "version": version.version,
        "kind": version.kind,
        "system_prompt": version.system_prompt,
        "output_format": version.output_format,
        "pass_threshold": float(version.pass_threshold),
        "rules": list(version.rules_json or []),
        "cases": _cases_to_dicts(cases_for_dataset_version(session, version.dataset_version_id)),
    }
    if version.output_schema_json is not None:
        package["output_schema"] = version.output_schema_json
    if version.description is not None:
        package["description"] = version.description
    if version.tags_json:
        package["tags"] = list(version.tags_json)
    if version.provenance_json is not None:
        package["provenance"] = version.provenance_json
    return package
