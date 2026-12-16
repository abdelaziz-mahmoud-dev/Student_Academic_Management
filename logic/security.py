import hashlib, hmac, os

ITERATIONS = 150_000


def hash_password(password, salt=None):
    """Return (hash_hex, salt_hex) using PBKDF2-HMAC-SHA256."""
    salt = salt or os.urandom(16).hex()
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), bytes.fromhex(salt), ITERATIONS)
    return digest.hex(), salt


def verify_password(password, pw_hash, salt):
    return hmac.compare_digest(hash_password(password, salt)[0], pw_hash)
