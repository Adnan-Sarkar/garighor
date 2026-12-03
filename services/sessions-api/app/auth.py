from dataclasses import dataclass

import jwt
from fastapi import Request

from .errors import ApiError

ISSUER = "garighor-users-api"
STAFF_ROLES = ("owner", "caretaker")


@dataclass(frozen=True)
class Staff:
    username: str
    role: str
    token: str


def verify_token(token: str, secret: str) -> dict:
    return jwt.decode(token, secret, algorithms=["HS256"], issuer=ISSUER)


def staff_from_request(request: Request) -> Staff:
    header = request.headers.get("authorization", "")
    scheme, _, token = header.partition(" ")
    if scheme.lower() != "bearer" or not token:
        raise ApiError(401, "Missing bearer token")
    try:
        claims = verify_token(token, request.app.state.settings.jwt_secret)
    except jwt.PyJWTError:
        raise ApiError(401, "Invalid or expired token") from None
    role = claims.get("role")
    if role not in STAFF_ROLES:
        raise ApiError(403, "Not allowed")
    return Staff(username=str(claims.get("username") or claims.get("sub", "")), role=role, token=token)
