"""Identity Provider (SSO): signs who the user is, so nobody can change it in the chat."""
import base64
import hashlib
import hmac
import json
import os
import secrets
import time

# New on every start and kept if the code reloads. A real one lives in a secrets manager.
SECRET = os.environ.setdefault("SSO_SECRET", secrets.token_hex(32)).encode()
USERS = {
    "mona": {"id": "C1", "role": "customer", "country": "EG"},
    "faisal": {"id": "C2", "role": "customer", "country": "SA"},
    "sara": {"id": "A1", "role": "support_agent", "country": "EG"},
    "omar": {"id": "P1", "role": "policy_owner", "country": "EG"},
}


def _sign(body):
    return hmac.new(SECRET, body.encode(), hashlib.sha256).hexdigest()


def login(user):
    claims = {**USERS[user], "expires": time.time() + 3600}
    body = base64.urlsafe_b64encode(json.dumps(claims).encode()).decode()
    return f"{body}.{_sign(body)}"


def verify(token, role):
    """Return the user's claims, or refuse a changed, expired or wrong-role token."""
    body, _, signature = token.rpartition(".")
    if not hmac.compare_digest(signature, _sign(body)):
        raise PermissionError("Invalid login")
    claims = json.loads(base64.urlsafe_b64decode(body))
    if claims["expires"] < time.time() or claims["role"] != role:
        raise PermissionError("Not allowed")
    return claims
