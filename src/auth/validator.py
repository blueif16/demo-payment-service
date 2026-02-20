# src/auth/validator.py
#
# Auth service validator — no bugs in v0.3.
# Included for service catalog completeness.

import time
import hmac
import hashlib


def validate_token(token: str, secret: str) -> dict:
    """Validate a JWT-like token and return the payload.

    This is a simplified token validator for the demo.
    No actual JWT library — just HMAC signature verification.

    Returns:
        dict with 'valid' boolean and 'payload' if valid.
    """
    try:
        parts = token.split('.')
        if len(parts) != 3:
            return {'valid': False, 'error': 'Invalid token format'}

        header_b64, payload_b64, signature = parts

        # Verify signature
        expected_sig = hmac.new(
            secret.encode(),
            f"{header_b64}.{payload_b64}".encode(),
            hashlib.sha256,
        ).hexdigest()

        if not hmac.compare_digest(signature, expected_sig):
            return {'valid': False, 'error': 'Invalid signature'}

        # Decode payload (simplified — not real base64url in demo)
        import json
        import base64
        payload = json.loads(base64.b64decode(payload_b64 + '=='))

        # Check expiry
        if payload.get('exp', 0) <= time.time():
            return {'valid': False, 'error': 'Token expired'}

        return {'valid': True, 'payload': payload}

    except Exception as e:
        return {'valid': False, 'error': str(e)}


def create_token(user_id: str, secret: str, ttl_seconds: int = 3600) -> str:
    """Create a simple signed token for testing."""
    import json
    import base64

    header = base64.b64encode(json.dumps({'alg': 'HS256'}).encode()).decode().rstrip('=')
    payload_data = {
        'sub': user_id,
        'iat': int(time.time()),
        'exp': int(time.time()) + ttl_seconds,
    }
    payload = base64.b64encode(json.dumps(payload_data).encode()).decode().rstrip('=')

    signature = hmac.new(
        secret.encode(),
        f"{header}.{payload}".encode(),
        hashlib.sha256,
    ).hexdigest()

    return f"{header}.{payload}.{signature}"
