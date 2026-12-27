import pytest

from app.providers.lmstudio import LmStudioError, normalize_base_url, validate_host


def test_normalize_accepts_loopback_with_trailing_slash() -> None:
    assert normalize_base_url("http://127.0.0.1:1234/") == "http://127.0.0.1:1234"


def test_normalize_lowercases_host_and_keeps_port() -> None:
    assert normalize_base_url("http://LOCALHOST:1234") == "http://localhost:1234"


@pytest.mark.parametrize(
    "raw",
    [
        "http://user:pass@127.0.0.1:1234",  # embedded credentials
        "http://127.0.0.1:1234#fragment",  # fragment
        "http://127.0.0.1:1234/api/v1/models",  # API path, not a root URL
        "http://127.0.0.1:1234/v1",  # API path
        "ftp://127.0.0.1:1234",  # non HTTP(S)
        "http://127.0.0.1:99999",  # invalid port
        "http://127.0.0.1:0",  # invalid port
        "not-a-url",
        "",
    ],
)
def test_normalize_rejects_invalid_urls(raw: str) -> None:
    with pytest.raises(LmStudioError) as excinfo:
        normalize_base_url(raw)
    assert excinfo.value.kind == "invalid_url"


def test_validate_host_accepts_loopback_literals() -> None:
    assert validate_host("127.0.0.1") == ["127.0.0.1"]
    assert validate_host("127.0.0.2") == ["127.0.0.2"]


def test_validate_host_rejects_private_ip_by_default() -> None:
    with pytest.raises(LmStudioError) as excinfo:
        validate_host("192.168.1.10")
    assert excinfo.value.kind == "forbidden_host"


def test_validate_host_accepts_private_ip_when_opted_in() -> None:
    assert validate_host("192.168.1.10", allow_private_networks=True) == ["192.168.1.10"]


def test_validate_host_always_rejects_metadata_and_link_local() -> None:
    for host in ("169.254.169.254", "169.254.1.1"):
        with pytest.raises(LmStudioError):
            validate_host(host, allow_private_networks=True)


def test_validate_host_rejects_public_ip() -> None:
    with pytest.raises(LmStudioError):
        validate_host("8.8.8.8", allow_private_networks=True)


def test_validate_host_rejects_mixed_resolution() -> None:
    resolver = lambda _host: ["127.0.0.1", "8.8.8.8"]  # noqa: E731
    with pytest.raises(LmStudioError) as excinfo:
        validate_host("lmstudio.local", resolver=resolver)
    assert excinfo.value.kind == "forbidden_host"


def test_validate_host_rejects_unresolvable_hostname() -> None:
    def resolver(_host: str) -> list[str]:
        raise OSError("no such host")

    with pytest.raises(LmStudioError) as excinfo:
        validate_host("lmstudio.local", resolver=resolver)
    assert excinfo.value.kind == "unresolvable_host"
