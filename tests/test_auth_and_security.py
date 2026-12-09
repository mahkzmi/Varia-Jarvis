from datetime import datetime, timedelta, timezone

import jwt
from fastapi.testclient import TestClient

from jarvis.api import create_app
from jarvis.auth import create_supabase_owner_resolver


def test_supabase_hs256_resolver_accepts_valid_authenticated_token():
    secret = "local-test-secret-that-is-long-enough"
    issuer = "https://example-project.supabase.co/auth/v1"
    resolver = create_supabase_owner_resolver("https://example-project.supabase.co", jwt_secret=secret)
    now = datetime.now(timezone.utc)
    token = jwt.encode({
        "sub": "user-123",
        "aud": "authenticated",
        "iss": issuer,
        "iat": now,
        "exp": now + timedelta(minutes=5),
        "role": "authenticated",
    }, secret, algorithm="HS256")
    assert resolver(token) == "user-123"


def test_supabase_resolver_rejects_wrong_audience_and_expired_tokens():
    secret = "local-test-secret-that-is-long-enough"
    issuer = "https://example-project.supabase.co/auth/v1"
    resolver = create_supabase_owner_resolver("https://example-project.supabase.co", jwt_secret=secret)
    now = datetime.now(timezone.utc)
    wrong_audience = jwt.encode({
        "sub": "user-123", "aud": "anon", "iss": issuer,
        "iat": now, "exp": now + timedelta(minutes=5),
    }, secret, algorithm="HS256")
    expired = jwt.encode({
        "sub": "user-123", "aud": "authenticated", "iss": issuer,
        "iat": now - timedelta(minutes=10), "exp": now - timedelta(minutes=1),
    }, secret, algorithm="HS256")
    assert resolver(wrong_audience) is None
    assert resolver(expired) is None


def test_api_adds_security_headers_and_allowlisted_cors(tmp_path):
    app = create_app(
        database_path=str(tmp_path / "security.sqlite3"),
        owner_resolver=lambda token: "owner" if token == "valid" else None,
        cors_origins=["https://app.example.test"],
    )
    client = TestClient(app)
    response = client.get("/health")
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["x-frame-options"] == "DENY"
    assert response.headers["referrer-policy"] == "strict-origin-when-cross-origin"

    preflight = client.options(
        "/v1/farms",
        headers={
            "Origin": "https://app.example.test",
            "Access-Control-Request-Method": "GET",
            "Access-Control-Request-Headers": "authorization",
        },
    )
    assert preflight.status_code == 200
    assert preflight.headers["access-control-allow-origin"] == "https://app.example.test"


def test_api_does_not_allow_unlisted_cors_origins(tmp_path):
    app = create_app(
        database_path=str(tmp_path / "cors.sqlite3"),
        owner_resolver=lambda token: "owner",
        cors_origins=["https://trusted.example.test"],
    )
    client = TestClient(app)
    response = client.options(
        "/v1/farms",
        headers={
            "Origin": "https://untrusted.example.test",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert "access-control-allow-origin" not in response.headers
