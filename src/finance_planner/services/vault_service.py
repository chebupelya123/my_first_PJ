import os

from argon2.low_level import Type, hash_secret_raw
from cryptography.fernet import Fernet, InvalidToken

VERIFIER_PLAINTEXT = b"vault-check-v1" #1

def derive_key(master_password:str, salt:bytes) -> bytes:
    """Argon2id → 32-байтный ключ → urlsafe-base64 для Fernet."""

    raw = hash_secret_raw(
        secret=master_password.encode(),
        salt=salt,
        time_cost=3,
        memory_cost=65536,
        parallelism=4,
        hash_len=32,
        type=Type.ID
    )
    import base64
    return base64.urlsafe_b64encode(raw)

def encrypt(master_password:str, salt:bytes, plaintext:str) -> bytes:
    key = derive_key(master_password, salt)
    return Fernet(key).encrypt(plaintext.encode())

def decrypt(master_password:str, salt:bytes, ciphertext:bytes) -> str:
    key = derive_key(master_password, salt)
    return Fernet(key).decrypt(ciphertext).decode()

def new_salt() -> bytes:
    return os.urandom(16)

def build_verifier(master_password:str, salt:bytes) -> bytes:
    return encrypt(master_password, salt, VERIFIER_PLAINTEXT.decode()) #salt

def check_verifier(master_password:str, salt:bytes, verifier:bytes) -> bool:
    try:
        return decrypt(master_password, salt, verifier) == VERIFIER_PLAINTEXT.decode()
    except InvalidToken:
        return False
