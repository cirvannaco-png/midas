import json
from datetime import datetime, timezone

import jwt
import pytest
from unittest.mock import AsyncMock
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi import HTTPException
from pydantic import ValidationError

from app.config import Settings, _validate_https_origin
from app.database import async_session
from app.github_oidc import (
    EXPECTED_WORKFLOW_REF,
    GITHUB_OIDC_ISSUER,
    consume_github_oidc_jti,
    validate_github_oidc_claims,
    verify_github_oidc,
)


def valid_claims(jti="github-run-123"):
    now = int(datetime.now(timezone.utc).timestamp())
    return {
        "repository": "cirvannaco-png/midas",
        "repository_id": "1449162974",
        "repository_owner_id": "275909084",
        "actor_id": "275909084",
        "ref": "refs/heads/main",
        "sub": "repo:cirvannaco-png/midas:environment:production",
        "environment": "production",
        "event_name": "workflow_dispatch",
        "workflow_ref": EXPECTED_WORKFLOW_REF,
        "jti": jti,
        "iat": now,
        "exp": now + 300,
    }


def test_https_origin_must_be_exact_bare_origin():
    assert _validate_https_origin("https://midas.example.com", "MIDAS_PUBLIC_ORIGIN") == "https://midas.example.com"
    assert _validate_https_origin("https://MIDAS.EXAMPLE.COM/", "MIDAS_PUBLIC_ORIGIN") == "https://midas.example.com"
    for invalid in (
        "http://midas.example.com",
        "https://midas.example.com/api",
        "https://user:pass@midas.example.com",
        "https://midas.example.com:8443",
        "https://*.onrender.com",
    ):
        with pytest.raises(ValueError):
            _validate_https_origin(invalid, "MIDAS_PUBLIC_ORIGIN")


def test_github_oidc_claims_are_bound_to_exact_repo_and_workflow():
    validate_github_oidc_claims(valid_claims())


@pytest.mark.parametrize(
    ("claim", "value"),
    [
        ("repository", "attacker/repo"),
        ("repository_id", "1"),
        ("repository_owner_id", "2"),
        ("actor_id", "2"),
        ("ref", "refs/heads/feature"),
        ("sub", "repo:attacker/repo:environment:production"),
        ("environment", "staging"),
        ("event_name", "push"),
        ("workflow_ref", "attacker/workflow.yml@refs/heads/main"),
    ],
)
def test_github_oidc_claims_reject_untrusted_context(claim, value):
    claims = valid_claims()
    claims[claim] = value
    with pytest.raises(ValueError):
        validate_github_oidc_claims(claims)


@pytest.mark.asyncio
async def test_github_oidc_jti_is_single_use():
    claims = valid_claims("one-use-token")
    async with async_session() as session:
        await consume_github_oidc_jti(session, claims)
    async with async_session() as session:
        with pytest.raises(HTTPException) as exc:
            await consume_github_oidc_jti(session, claims)
        assert exc.value.status_code == 401


def test_production_requires_explicit_origin_and_render_match(monkeypatch):
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("DATABASE_URL", "postgresql+asyncpg://midas:secret@db.example.com/midas")
    monkeypatch.setenv("RENDER_EXTERNAL_URL", "https://midas.example.com")
    monkeypatch.setenv("MIDAS_PUBLIC_ORIGIN", "")
    with pytest.raises(ValidationError, match="MIDAS_PUBLIC_ORIGIN is required"):
        Settings()
    monkeypatch.setenv("MIDAS_PUBLIC_ORIGIN", "https://other.example.com")
    with pytest.raises(ValidationError, match="must exactly match"):
        Settings()
    monkeypatch.setenv("MIDAS_PUBLIC_ORIGIN", "https://midas.example.com")
    monkeypatch.setenv("ALLOWED_ORIGINS", "https://ui.example.com")
    configured = Settings()
    assert configured.public_origin == "https://midas.example.com"
    assert configured.trusted_hosts == ["midas.example.com"]
    assert configured.allowed_origins_list == ["https://midas.example.com", "https://ui.example.com"]


@pytest.mark.asyncio
async def test_signed_github_oidc_token_is_verified_and_replay_blocked(monkeypatch):
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    public_jwk = json.loads(jwt.algorithms.RSAAlgorithm.to_jwk(private_key.public_key()))
    public_jwk.update({"kid": "test-kid", "use": "sig", "alg": "RS256"})

    class FakeResponse:
        def raise_for_status(self):
            return None

        def json(self):
            return {"keys": [public_jwk]}

    class FakeClient:
        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc, tb):
            return None

        async def get(self, url):
            assert url.endswith("/.well-known/jwks")
            return FakeResponse()

    monkeypatch.setattr("app.github_oidc.httpx.AsyncClient", lambda **kwargs: FakeClient())
    now = int(datetime.now(timezone.utc).timestamp())
    claims = valid_claims("signed-one-use-token")
    claims.update({
        "iss": GITHUB_OIDC_ISSUER,
        "aud": "midas-production-health",
        "iat": now - 1,
        "nbf": now - 1,
        "exp": now + 300,
    })
    token = jwt.encode(claims, private_key, algorithm="RS256", headers={"kid": "test-kid"})
    async with async_session() as session:
        accepted = await verify_github_oidc("Bearer " + token, session)
        assert accepted["repository"] == "cirvannaco-png/midas"
    async with async_session() as session:
        with pytest.raises(HTTPException) as exc:
            await verify_github_oidc("Bearer " + token, session)
        assert exc.value.status_code == 401


def test_production_health_route_requires_oidc(client):
    response = client.get("/ops/health")
    assert response.status_code == 401


def test_production_health_route_is_read_only_and_oidc_gated(client, monkeypatch):
    from app.github_oidc import verify_github_oidc
    from app.main import app

    monkeypatch.setattr("app.api.production_ops.check_db_connection", AsyncMock(return_value=True))
    app.dependency_overrides[verify_github_oidc] = lambda: valid_claims("route-probe")
    try:
        response = client.get("/ops/health")
    finally:
        app.dependency_overrides.pop(verify_github_oidc, None)
    assert response.status_code == 200
    assert response.json()["status"] == "online"
    assert response.json()["service"] == "midas"
