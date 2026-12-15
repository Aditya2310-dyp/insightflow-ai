"""Password hashing with scrypt from Python's standard library."""

import base64
import hashlib
import hmac
import os

N, R, P = 2**14, 8, 1


def _derive(password: str, salt: bytes) -> bytes:
    return hashlib.scrypt(
        password.encode("utf-8"), salt=salt, n=N, r=R, p=P, dklen=32
    )


def hash_password(password: str) -> str:
    salt = os.urandom(16)
    digest = _derive(password, salt)
    return "scrypt${}${}".format(
        base64.b64encode(salt).decode(), base64.b64encode(digest).decode()
    )


def verify_password(password: str, stored: str) -> bool:
    try:
        _, salt, digest = stored.split("$")
        expected = base64.b64decode(digest)
        actual = _derive(password, base64.b64decode(salt))
    except (ValueError, TypeError):
        return False

    return hmac.compare_digest(actual, expected)


# Used to keep login timing similar when the email does not exist.
DUMMY_HASH = hash_password("not-a-real-password")