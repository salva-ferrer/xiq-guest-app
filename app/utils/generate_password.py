import re
import secrets
import random


def generate_password(length=8):
    return ''.join(str(random.randint(0, 9)) for _ in range(length))


def generate_username(email: str) -> str:
    prefix = email.split('@')[0]
    prefix = prefix.lower()
    prefix = re.sub(r'[^a-z0-9.]', '.', prefix)
    prefix = prefix[:28]
    suffix = secrets.token_hex(2)
    return f"{prefix}_{suffix}"
