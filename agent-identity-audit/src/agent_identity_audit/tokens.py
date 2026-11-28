"""Read an access token and say who a policy engine will evaluate.

This decodes the payload WITHOUT verifying the signature. Use it only to inspect a token you
already have (for example, one your agent logged in a test tenant). Never use it to make an
authorisation decision.

Microsoft identity platform access tokens carry delegated permissions in the ``scp`` claim and
application permissions in the ``roles`` claim. A token with ``scp`` was issued to a client acting
for a user: the user is the subject. A token with ``roles`` and no ``scp`` is app-only: the
calling identity is the subject.
"""

from __future__ import annotations

import base64
import json
from dataclasses import dataclass


@dataclass(frozen=True)
class TokenReading:
    kind: str  # "delegated" | "app-only" | "unknown"
    subject: str
    client: str
    permissions: tuple[str, ...]
    policy_target: str
    note: str = ""


def _b64url_decode(segment: str) -> bytes:
    padding = "=" * (-len(segment) % 4)
    return base64.urlsafe_b64decode(segment + padding)


def decode_claims(token: str) -> dict:
    """Return the payload of a JWT without checking its signature."""
    parts = token.strip().split(".")
    if len(parts) < 2:
        raise ValueError("not a JWT: expected header.payload[.signature]")
    return json.loads(_b64url_decode(parts[1]))


def read_claims(claims: dict) -> TokenReading:
    client = str(claims.get("azp") or claims.get("appid") or "?")
    if "scp" in claims:
        user = claims.get("preferred_username") or claims.get("upn") or claims.get("oid") or "?"
        return TokenReading(
            kind="delegated",
            subject=f"user {user}",
            client=client,
            permissions=tuple(str(claims["scp"]).split()),
            policy_target="the user: Conditional Access evaluates the person's policies, not the agent's",
            note="If the subject is an agent's own user account, it is governed as that account; check the "
            "directory to tell it apart from a person.",
        )
    if "roles" in claims:
        return TokenReading(
            kind="app-only",
            subject=f"identity {claims.get('oid', '?')}",
            client=client,
            permissions=tuple(claims["roles"]),
            policy_target="the calling identity: for an agent identity, policies on the agent or its blueprint",
        )
    return TokenReading(
        kind="unknown",
        subject=str(claims.get("sub", "?")),
        client=client,
        permissions=(),
        policy_target="unknown: no scp or roles claim",
    )


def read_token(token: str) -> TokenReading:
    return read_claims(decode_claims(token))


def unsigned_token(claims: dict) -> str:
    """Build an unsigned JWT for demos and tests (alg=none). It will be rejected by any real API."""

    def enc(obj: dict) -> str:
        raw = json.dumps(obj, separators=(",", ":")).encode()
        return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()

    return f"{enc({'alg': 'none', 'typ': 'JWT'})}.{enc(claims)}."
