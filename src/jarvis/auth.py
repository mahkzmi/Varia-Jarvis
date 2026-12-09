"""Supabase-compatible bearer-token verification.

Supports legacy HS256 project JWT secrets and asymmetric Supabase signing keys
published through the project's JWKS endpoint. Missing configuration fails closed.
"""
from __future__ import annotations

import os
from typing import Callable
from urllib.parse import urlparse

import jwt
from jwt import PyJWKClient
from jwt.exceptions import InvalidTokenError, PyJWKClientError


_ASYMMETRIC_ALGORITHMS = ("ES256", "RS256", "EdDSA")
_REQUIRED_CLAIMS = ["exp", "iat", "sub", "aud", "iss"]


def create_supabase_owner_resolver(
    supabase_url: str,
    *,
    jwt_secret: str | None = None,
    jwks_client: PyJWKClient | None = None,
) -> Callable[[str], str | None]:
    """Build a resolver that returns the authenticated Supabase user's UUID.

    The issuer is fixed to the supplied project URL. Audience is restricted to
    Supabase's authenticated users. Tokens missing required claims or failing
    signature, issuer, audience or expiry checks are rejected.
    """
    base = supabase_url.rstrip("/")
    parsed = urlparse(base)
    if parsed.scheme not in {"https", "http"} or not parsed.netloc:
        raise ValueError("SUPABASE_URL must be an absolute HTTP(S) URL")
    issuer = base + "/auth/v1"
    client = jwks_client
    if not jwt_secret and client is None:
        client = PyJWKClient(base + "/auth/v1/.well-known/jwks.json", timeout=5)

    def resolve(token: str) -> str | None:
        try:
            if jwt_secret:
                claims = jwt.decode(
                    token,
                    jwt_secret,
                    algorithms=["HS256"],
                    audience="authenticated",
                    issuer=issuer,
                    options={"require": _REQUIRED_CLAIMS},
                )
            else:
                header = jwt.get_unverified_header(token)
                algorithm = header.get("alg")
                if algorithm not in _ASYMMETRIC_ALGORITHMS:
                    return None
                signing_key = client.get_signing_key_from_jwt(token)
                claims = jwt.decode(
                    token,
                    signing_key.key,
                    algorithms=[algorithm],
                    audience="authenticated",
                    issuer=issuer,
                    options={"require": _REQUIRED_CLAIMS},
                )
            subject = claims.get("sub")
            return subject if isinstance(subject, str) and subject.strip() else None
        except (InvalidTokenError, PyJWKClientError, ValueError, TypeError):
            return None

    return resolve


def owner_resolver_from_env() -> Callable[[str], str | None] | None:
    """Load Supabase auth settings from environment; return None if unconfigured."""
    supabase_url = os.getenv("SUPABASE_URL", "").strip()
    if not supabase_url:
        return None
    secret = os.getenv("SUPABASE_JWT_SECRET", "").strip() or None
    return create_supabase_owner_resolver(supabase_url, jwt_secret=secret)
