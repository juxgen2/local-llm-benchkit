"""Native LM Studio adapter (spec 3.1–3.2).

Pure helpers (URL normalisation, host guard, inventory parsing) live
here so they can be tested without network access. The HTTP client is
injectable through an ``httpx`` transport, which is how tests simulate
the ``recette/`` inventories offline.
"""

import hashlib
import ipaddress
import socket
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any
from urllib.parse import urlsplit

import httpx

CONNECT_TIMEOUT = 5.0
READ_TIMEOUT = 10.0

# Link-local covers the cloud metadata address (169.254.169.254).
FORBIDDEN_NETWORKS = [
    ipaddress.ip_network("169.254.0.0/16"),
    ipaddress.ip_network("100.64.0.0/10"),  # carrier-grade NAT / shared space
]


class LmStudioError(Exception):
    """Upstream error with a stable kind for mapping to API/health states."""

    def __init__(self, kind: str, message: str) -> None:
        super().__init__(message)
        self.kind = kind
        self.message = message


Resolver = Callable[[str], list[str]]


def _default_resolver(host: str) -> list[str]:
    """Resolve a hostname to IP literals via the system resolver."""
    infos = socket.getaddrinfo(host, None, proto=socket.IPPROTO_TCP)
    addresses: list[str] = []
    for info in infos:
        address = info[4][0]
        if address not in addresses:
            addresses.append(address)
    if not addresses:
        raise OSError(f"no addresses for {host}")
    return addresses


def normalize_base_url(raw: str) -> str:
    """Normalise a root URL, rejecting credentials, fragments and API paths."""
    try:
        parts = urlsplit(raw.strip())
    except ValueError as exc:
        raise LmStudioError("invalid_url", f"Malformed URL: {raw!r}") from exc
    if parts.scheme not in ("http", "https"):
        raise LmStudioError("invalid_url", "URL scheme must be http or https")
    if parts.username or parts.password:
        raise LmStudioError("invalid_url", "URL must not embed credentials")
    if parts.fragment:
        raise LmStudioError("invalid_url", "URL must not contain a fragment")
    if parts.path not in ("", "/"):
        raise LmStudioError("invalid_url", "URL must be a root URL, without an API path")
    host = parts.hostname
    if not host:
        raise LmStudioError("invalid_url", "URL must contain a host")
    try:
        port = parts.port
    except ValueError as exc:
        raise LmStudioError("invalid_url", "URL port is invalid") from exc
    if port is not None and not 1 <= port <= 65535:
        raise LmStudioError("invalid_url", "URL port is out of range")
    host_part = f"[{host}]" if ":" in host and not host.startswith("[") else host
    return f"{parts.scheme}://{host_part}" + (f":{port}" if port is not None else "")


def _is_loopback(address: str) -> bool:
    try:
        return ipaddress.ip_address(address).is_loopback
    except ValueError:
        return False


def _is_forbidden_address(address: str) -> bool:
    try:
        ip = ipaddress.ip_address(address)
    except ValueError:
        return True
    if ip.is_link_local or ip.is_multicast or ip.is_unspecified or ip.is_reserved:
        return True
    return any(ip in network for network in FORBIDDEN_NETWORKS)


def validate_host(
    host: str,
    *,
    allow_private_networks: bool = False,
    resolver: Resolver | None = None,
) -> list[str]:
    """Resolve *host* and require every address to be loopback or (opt-in) private."""
    resolve = resolver or _default_resolver
    try:
        ipaddress.ip_address(host)
    except ValueError:
        try:
            addresses = resolve(host)
        except Exception as exc:
            raise LmStudioError("unresolvable_host", f"Cannot resolve host {host!r}") from exc
    else:
        addresses = [host]
    for address in addresses:
        if _is_loopback(address):
            continue
        if allow_private_networks:
            try:
                if ipaddress.ip_address(address).is_private and not _is_forbidden_address(address):
                    continue
            except ValueError:
                pass
        raise LmStudioError(
            "forbidden_host", f"Host {host!r} resolves to a non-local address ({address})"
        )
    return addresses


@dataclass
class ParsedInstance:
    remote_id: str
    config: dict[str, Any] | None = None


@dataclass
class ParsedModel:
    model_key: str
    variant_key: str
    eligible: bool
    metadata: dict[str, Any]
    instances: list[ParsedInstance] = field(default_factory=list)


def _fingerprint_variant(raw: dict[str, Any]) -> str:
    """Stable fingerprint from known format/quantisation fields."""
    quantization = raw.get("quantization") if isinstance(raw.get("quantization"), dict) else {}
    payload = "|".join(
        [
            str(raw.get("format") or "unknown"),
            str(quantization.get("name") or "unknown"),
            str(quantization.get("bits_per_weight") or "unknown"),
        ]
    )
    return "fp:" + hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]


def _variant_keys(raw: dict[str, Any]) -> tuple[list[str], bool]:
    """Return (variant keys, verified) for one inventory entry."""
    selected = raw.get("selected_variant")
    if isinstance(selected, str) and selected:
        return [selected], True
    variants = raw.get("variants")
    if isinstance(variants, list) and variants:
        keys: list[str] = []
        for variant in variants:
            if isinstance(variant, str) and variant:
                keys.append(variant)
            elif isinstance(variant, dict) and (variant.get("id") or variant.get("name")):
                keys.append(str(variant.get("id") or variant.get("name")))
            else:
                return [_fingerprint_variant(raw)], False
        if len(set(keys)) == len(keys):
            return keys, True
        return [_fingerprint_variant(raw)], False
    return [_fingerprint_variant(raw)], True


def parse_model_entry(raw: Any) -> list[ParsedModel]:
    """Expand one inventory entry into one row per distinguishable variant."""
    if not isinstance(raw, dict) or not isinstance(raw.get("key"), str) or not raw["key"]:
        raise LmStudioError("incompatible", "Inventory entry without a string key")
    instances: list[ParsedInstance] = []
    loaded = raw.get("loaded_instances")
    if isinstance(loaded, list):
        for item in loaded:
            if isinstance(item, dict) and isinstance(item.get("id"), str) and item["id"]:
                config = item.get("config") if isinstance(item.get("config"), dict) else None
                instances.append(ParsedInstance(remote_id=item["id"], config=config))
    metadata = {key: value for key, value in raw.items() if key != "loaded_instances"}
    metadata["eligible"] = raw.get("type") == "llm"
    variant_keys, verified = _variant_keys(raw)
    metadata["variant_verified"] = verified
    return [
        ParsedModel(
            model_key=raw["key"],
            variant_key=variant_key,
            eligible=raw.get("type") == "llm",
            metadata=dict(metadata),
            instances=list(instances),
        )
        for variant_key in variant_keys
    ]


def parse_models_payload(payload: Any) -> list[ParsedModel]:
    """Parse a ``GET /api/v1/models`` response body."""
    if not isinstance(payload, dict) or not isinstance(payload.get("models"), list):
        raise LmStudioError("incompatible", "Response has no models array")
    parsed: list[ParsedModel] = []
    for entry in payload["models"]:
        parsed.extend(parse_model_entry(entry))
    return parsed


_STATUS_KINDS = {
    401: "auth",
    403: "auth",
    404: "not_found",
    429: "rate_limited",
    503: "unavailable",
}


async def fetch_models(
    base_url: str,
    *,
    transport: httpx.AsyncBaseTransport | httpx.BaseTransport | None = None,
    resolver: Resolver | None = None,
    allow_private_networks: bool = False,
    secret: str | None = None,
    timeout: httpx.Timeout | None = None,
) -> list[ParsedModel]:
    """Fetch and parse the LM Studio inventory. No redirects, no env proxies."""
    host = urlsplit(base_url).hostname or ""
    validate_host(host, allow_private_networks=allow_private_networks, resolver=resolver)
    headers = {"Accept": "application/json"}
    if secret:
        headers["Authorization"] = f"Bearer {secret}"
    client_kwargs: dict[str, Any] = {
        "headers": headers,
        "follow_redirects": False,
        "trust_env": False,
        "timeout": timeout
        or httpx.Timeout(
            connect=CONNECT_TIMEOUT, read=READ_TIMEOUT, write=CONNECT_TIMEOUT, pool=CONNECT_TIMEOUT
        ),
    }
    if transport is not None:
        client_kwargs["transport"] = transport
    try:
        async with httpx.AsyncClient(**client_kwargs) as client:
            response = await client.get(f"{base_url}/api/v1/models")
    except httpx.TimeoutException as exc:
        raise LmStudioError("timeout", "LM Studio request timed out") from exc
    except httpx.HTTPError as exc:
        raise LmStudioError(
            "network", f"Cannot reach LM Studio server: {exc.__class__.__name__}"
        ) from exc
    if response.status_code != 200:
        kind = _STATUS_KINDS.get(response.status_code, "unavailable")
        raise LmStudioError(kind, f"LM Studio returned HTTP {response.status_code}")
    try:
        payload = response.json()
    except ValueError as exc:
        raise LmStudioError("invalid_json", "LM Studio returned invalid JSON") from exc
    return parse_models_payload(payload)
