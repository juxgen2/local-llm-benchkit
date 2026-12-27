"""Inventory service: server test/sync and default selection.

Sync never purges history: unseen models are marked unavailable,
preferences (``selected_default``) are preserved, and a failed sync
keeps the previous catalogue untouched, recording only health/error.
"""

from datetime import UTC, datetime
from typing import Any

import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import ApiError
from app.core.secrets import resolve_secret_ref
from app.db.models import Instance, Machine, Model, Server
from app.providers.lmstudio import (
    LmStudioError,
    ParsedModel,
    fetch_models,
    normalize_base_url,
    validate_host,
)

HEALTH_BY_KIND = {
    "auth": "auth_failed",
    "not_found": "not_found",
    "rate_limited": "rate_limited",
    "unavailable": "unreachable",
    "network": "unreachable",
    "timeout": "unreachable",
    "invalid_json": "incompatible",
    "incompatible": "incompatible",
    "forbidden_host": "forbidden_host",
    "unresolvable_host": "unresolvable_host",
    "invalid_url": "invalid_url",
}

RETRYABLE_KINDS = {"rate_limited", "unavailable", "network", "timeout"}


def to_api_error(exc: LmStudioError) -> ApiError:
    if exc.kind == "invalid_url":
        return ApiError(422, "invalid_base_url", exc.message, field="base_url")
    if exc.kind in ("forbidden_host", "unresolvable_host"):
        return ApiError(422, exc.kind, exc.message, field="base_url")
    return ApiError(
        502,
        f"upstream_{exc.kind}" if exc.kind != "auth" else "upstream_auth",
        exc.message,
        retryable=exc.kind in RETRYABLE_KINDS,
    )


def _iso(value: datetime | None) -> str | None:
    return value.isoformat() if value is not None else None


def machine_to_dict(machine: Machine) -> dict[str, Any]:
    return {
        "id": machine.id,
        "label": machine.label,
        "chip": machine.chip,
        "ram_gib": machine.ram_gib,
        "os": machine.os,
        "resource_group": machine.resource_group,
        "archived_at": _iso(machine.archived_at),
        "created_at": _iso(machine.created_at),
        "updated_at": _iso(machine.updated_at),
    }


def server_to_dict(server: Server) -> dict[str, Any]:
    return {
        "id": server.id,
        "machine_id": server.machine_id,
        "label": server.label,
        "base_url": server.base_url,
        "secret_ref": server.secret_ref,
        "enabled": server.enabled,
        "health": server.health,
        "last_seen_at": _iso(server.last_seen_at),
        "last_error": server.last_error,
        "created_at": _iso(server.created_at),
        "updated_at": _iso(server.updated_at),
    }


def model_to_dict(model: Model, instances: list[Instance] | None = None) -> dict[str, Any]:
    return {
        "id": model.id,
        "server_id": model.server_id,
        "model_key": model.model_key,
        "variant_key": model.variant_key,
        "available": model.available,
        "eligible": bool(model.metadata_json.get("eligible")),
        "selected_default": model.selected_default,
        "metadata": model.metadata_json,
        "instances": [
            {
                "id": instance.id,
                "remote_id": instance.remote_id,
                "config": instance.config_json,
                "observed_at": _iso(instance.observed_at),
                "active": instance.active,
            }
            for instance in (instances or [])
        ],
    }


def _record_failure(server: Server, exc: LmStudioError) -> None:
    server.health = HEALTH_BY_KIND.get(exc.kind, "unreachable")
    server.last_error = exc.message


async def _fetch(
    server: Server,
    *,
    transport: httpx.AsyncBaseTransport | httpx.BaseTransport | None,
    resolver: Any,
    allow_private_networks: bool,
    secret_resolver: Any,
) -> list[ParsedModel]:
    return await fetch_models(
        server.base_url,
        transport=transport,
        resolver=resolver,
        allow_private_networks=allow_private_networks,
        secret=secret_resolver(server.secret_ref),
    )


async def test_server(
    session: Session,
    server: Server,
    *,
    transport: httpx.AsyncBaseTransport | httpx.BaseTransport | None = None,
    resolver: Any = None,
    allow_private_networks: bool = False,
    secret_resolver: Any = resolve_secret_ref,
) -> dict[str, Any]:
    """Connectivity probe: updates health only, never the catalogue."""
    try:
        parsed = await _fetch(
            server,
            transport=transport,
            resolver=resolver,
            allow_private_networks=allow_private_networks,
            secret_resolver=secret_resolver,
        )
    except LmStudioError as exc:
        _record_failure(server, exc)
        session.commit()
        raise to_api_error(exc) from exc
    server.health = "ok"
    server.last_seen_at = datetime.now(UTC)
    server.last_error = None
    session.commit()
    return {
        "reachable": True,
        "models_seen": len(parsed),
        "llm_count": sum(1 for entry in parsed if entry.eligible),
    }


def _upsert_model(session: Session, server: Server, parsed: ParsedModel) -> Model:
    model = session.scalar(
        select(Model).where(
            Model.server_id == server.id,
            Model.model_key == parsed.model_key,
            Model.variant_key == parsed.variant_key,
        )
    )
    if model is None:
        from app.db.models import new_id

        model = Model(
            id=new_id(),
            server_id=server.id,
            model_key=parsed.model_key,
            variant_key=parsed.variant_key,
        )
        session.add(model)
        session.flush()
    model.metadata_json = parsed.metadata
    model.available = True
    return model


def _sync_instances(session: Session, model: Model, parsed: ParsedModel) -> None:
    existing = session.scalars(select(Instance).where(Instance.model_id == model.id)).all()
    by_remote_id = {instance.remote_id: instance for instance in existing}
    for instance in existing:
        instance.active = False
    now = datetime.now(UTC)
    for wanted in parsed.instances:
        instance = by_remote_id.get(wanted.remote_id)
        if instance is None:
            session.add(
                Instance(
                    model_id=model.id,
                    remote_id=wanted.remote_id,
                    config_json=wanted.config,
                    observed_at=now,
                    active=True,
                )
            )
        else:
            instance.config_json = wanted.config
            instance.observed_at = now
            instance.active = True


async def sync_server(
    session: Session,
    server: Server,
    *,
    transport: httpx.AsyncBaseTransport | httpx.BaseTransport | None = None,
    resolver: Any = None,
    allow_private_networks: bool = False,
    secret_resolver: Any = resolve_secret_ref,
) -> dict[str, Any]:
    """Refresh the catalogue from LM Studio, preserving history on failure."""
    try:
        parsed = await _fetch(
            server,
            transport=transport,
            resolver=resolver,
            allow_private_networks=allow_private_networks,
            secret_resolver=secret_resolver,
        )
    except LmStudioError as exc:
        _record_failure(server, exc)
        session.commit()
        raise to_api_error(exc) from exc

    seen_ids: set[str] = set()
    for entry in parsed:
        model = _upsert_model(session, server, entry)
        seen_ids.add(model.id)
        _sync_instances(session, model, entry)

    # Mark unseen models unavailable; keep their rows and preferences.
    stale = session.scalars(
        select(Model).where(Model.server_id == server.id, Model.available.is_(True))
    ).all()
    for model in stale:
        if model.id not in seen_ids:
            model.available = False
            for instance in session.scalars(
                select(Instance).where(Instance.model_id == model.id, Instance.active.is_(True))
            ).all():
                instance.active = False

    server.health = "ok"
    server.last_seen_at = datetime.now(UTC)
    server.last_error = None
    session.commit()
    return {
        "models_seen": len(parsed),
        "llm_count": sum(1 for entry in parsed if entry.eligible),
        "instances_seen": sum(len(entry.instances) for entry in parsed),
        "health": "ok",
    }


def set_defaults(
    session: Session,
    server: Server,
    *,
    model_ids: list[str],
    visible_model_ids: list[str] | None = None,
) -> list[Model]:
    """Replace the default selection atomically.

    With ``visible_model_ids``, only those models are toggled (hidden
    selections are preserved); otherwise the whole server selection is
    replaced. Non-eligible or foreign models are rejected before any
    mutation.
    """
    models = session.scalars(select(Model).where(Model.server_id == server.id)).all()
    by_id = {model.id: model for model in models}
    selected = set(model_ids)
    unknown = selected - set(by_id)
    if unknown:
        raise ApiError(422, "unknown_model", "Unknown model id for this server", field="model_ids")
    for model_id in selected:
        if not by_id[model_id].metadata_json.get("eligible"):
            raise ApiError(
                422, "model_not_eligible", "Only llm models can be selected", field="model_ids"
            )
    targets = models
    if visible_model_ids is not None:
        unknown_visible = set(visible_model_ids) - set(by_id)
        if unknown_visible:
            raise ApiError(
                422, "unknown_model", "Unknown model id for this server", field="visible_model_ids"
            )
        targets = [by_id[model_id] for model_id in visible_model_ids]
    for model in targets:
        model.selected_default = model.id in selected
    session.commit()
    return sorted(models, key=lambda model: (model.model_key, model.variant_key))


def validate_server_url(raw: str, *, allow_private_networks: bool, resolver: Any = None) -> str:
    """Normalise a user-supplied URL; IP literals are host-checked now."""
    try:
        normalized = normalize_base_url(raw)
    except LmStudioError as exc:
        raise to_api_error(exc) from exc
    from urllib.parse import urlsplit

    host = urlsplit(normalized).hostname or ""
    try:
        import ipaddress

        ipaddress.ip_address(host)
    except ValueError:
        return normalized  # hostname: DNS guard runs on every connection
    try:
        validate_host(host, allow_private_networks=allow_private_networks, resolver=resolver)
    except LmStudioError as exc:
        raise to_api_error(exc) from exc
    return normalized
