from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from typing import Any

import httpx
import jwt
from fastapi import Depends, Header, HTTPException
from sqlalchemy import delete
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.database import get_session
from app.models import GitHubOIDCTokenReplay

GITHUB_OIDC_ISSUER = "https://token.actions.githubusercontent.com"
GITHUB_OIDC_JWKS_URL = "https://token.actions.githubusercontent.com/.well-known/jwks"
EXPECTED_REPOSITORY = "cirvannaco-png/midas"
EXPECTED_REPOSITORY_ID = "1449162974"
EXPECTED_OWNER_ID = "275909084"
EXPECTED_REF = "refs/heads/main"
EXPECTED_SUBJECT = "repo:cirvannaco-png/midas:environment:production"
EXPECTED_WORKFLOW_REF = "cirvannaco-png/midas/.github/workflows/production-health.yml@refs/heads/main"
JTI_PATTERN = re.compile(r"^[A-Za-z0-9._-]{1,128}$")


def validate_github_oidc_claims(claims: dict[str, Any]) -> None:
    expected = {
        "repository": EXPECTED_REPOSITORY,
        "repository_id": EXPECTED_REPOSITORY_ID,
        "repository_owner_id": EXPECTED_OWNER_ID,
        "actor_id": EXPECTED_OWNER_ID,
        "ref": EXPECTED_REF,
        "sub": EXPECTED_SUBJECT,
        "environment": "production",
        "event_name": "workflow_dispatch",
        "workflow_ref": EXPECTED_WORKFLOW_REF,
    }
    for key, value in expected.items():
        if str(claims.get(key, "")) != value:
            raise ValueError(f"GitHub OIDC claim {key} is not authorized")
    jti = claims.get("jti")
    if not isinstance(jti, str) or not JTI_PATTERN.fullmatch(jti):
        raise ValueError("GitHub OIDC jti is missing or malformed")
    exp = claims.get("exp")
    issued_at = claims.get("iat")
    if isinstance(exp, bool) or not isinstance(exp, (int, float)):
        raise ValueError("GitHub OIDC exp claim is missing or malformed")
    if isinstance(issued_at, bool) or not isinstance(issued_at, (int, float)):
        raise ValueError("GitHub OIDC iat claim is missing or malformed")
    if exp <= issued_at or exp - issued_at > 600:
        raise ValueError("GitHub OIDC token lifetime is invalid or exceeds ten minutes")


async def consume_github_oidc_jti(session: AsyncSession, claims: dict[str, Any]) -> None:
    now = datetime.now(timezone.utc)
    expires_at = datetime.fromtimestamp(int(claims["exp"]), tz=timezone.utc)
    if expires_at <= now:
        raise HTTPException(status_code=401, detail="Expired GitHub OIDC token")
    await session.execute(
        delete(GitHubOIDCTokenReplay).where(GitHubOIDCTokenReplay.expires_at <= now)
    )
    record = GitHubOIDCTokenReplay(
        jti=claims["jti"],
        expires_at=expires_at,
        consumed_at=now,
        repository_id=EXPECTED_REPOSITORY_ID,
        repository_owner_id=EXPECTED_OWNER_ID,
        workflow_ref=EXPECTED_WORKFLOW_REF,
        event_name="workflow_dispatch",
    )
    try:
        async with session.begin_nested():
            session.add(record)
            await session.flush()
    except IntegrityError as exc:
        raise HTTPException(status_code=401, detail="GitHub OIDC token replay detected") from exc
    await session.commit()


async def _github_signing_key(token: str):
    try:
        header = jwt.get_unverified_header(token)
    except jwt.PyJWTError as exc:
        raise ValueError("Malformed GitHub OIDC token header") from exc
    if header.get("alg") != "RS256" or not isinstance(header.get("kid"), str):
        raise ValueError("GitHub OIDC token must use a known RS256 signing key")
    async with httpx.AsyncClient(timeout=5.0, follow_redirects=False) as client:
        response = await client.get(GITHUB_OIDC_JWKS_URL)
        response.raise_for_status()
        jwks = response.json()
    key = next(
        (
            item for item in jwks.get("keys", [])
            if item.get("kid") == header["kid"]
            and item.get("kty") == "RSA"
            and item.get("use") == "sig"
            and item.get("alg") == "RS256"
        ),
        None,
    )
    if key is None:
        raise ValueError("GitHub OIDC signing key is unknown")
    return jwt.algorithms.RSAAlgorithm.from_jwk(json.dumps(key))


async def verify_github_oidc(
    authorization: str | None = Header(default=None, alias="Authorization"),
    session: AsyncSession = Depends(get_session),
) -> dict[str, Any]:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="GitHub OIDC bearer token required")
    token = authorization[7:].strip()
    if not token or len(token) > 16_384:
        raise HTTPException(status_code=401, detail="GitHub OIDC bearer token is malformed")
    try:
        signing_key = await _github_signing_key(token)
        claims = jwt.decode(
            token,
            signing_key,
            algorithms=["RS256"],
            audience=settings.GITHUB_OIDC_AUDIENCE,
            issuer=GITHUB_OIDC_ISSUER,
            leeway=30,
            options={"require": ["exp", "iat", "nbf", "iss", "aud", "sub", "jti"]},
        )
        validate_github_oidc_claims(claims)
    except httpx.HTTPError as exc:
        raise HTTPException(status_code=503, detail="GitHub OIDC signing keys unavailable") from exc
    except (jwt.PyJWTError, ValueError, KeyError, TypeError) as exc:
        raise HTTPException(status_code=401, detail="GitHub OIDC token is invalid or unauthorized") from exc
    await consume_github_oidc_jti(session, claims)
    return claims
