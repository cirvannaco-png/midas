from datetime import datetime, timezone

import pytest
from fastapi import HTTPException

from app.config import _validate_https_origin
from app.database import async_session
from app.github_oidc import (
    EXPECTED_WORKFLOW_REF,
    consume_github_oidc_jti,
    validate_github_oidc_claims,
)


def valid_claims(jti="github-run-123"):
    now = int(datetime.now(timezone.utc).timestamp())
    return {
        "repository": "cirvannaco-png/midas",
        "repository_id": "1449162974",
        "repository_owner_id": "275909084",
        "ref": "refs/heads/main",
        "sub": "repo:cirvannaco-png/midas:environment:production",
        "environment": "production",
        "event_name": "workflow_dispatch",
        "workflow_ref": EXPECTED_WORKFLOW_REF,
        "jti": jti,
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
