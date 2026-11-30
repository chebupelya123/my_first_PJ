import pytest
from cryptography.fernet import InvalidToken

from finance_planner.services import vault_service


def test_encrypt_decrypt_roundtrip() -> None:
    password = "my-master-password"
    salt = vault_service.new_salt()
    plaintext = "secret-value-123"

    ciphertext = vault_service.encrypt(password, salt, plaintext)
    decrypted = vault_service.decrypt(password, salt, ciphertext)

    assert decrypted == plaintext
    assert ciphertext != plaintext.encode()

def test_decrypt_with_wrong_password_raises() -> None:
    salt = vault_service.new_salt()
    ciphertext = vault_service.encrypt("correct-password", salt, "secret")
    with pytest.raises(InvalidToken):          # ← конкретный тип
        vault_service.decrypt("wrong-password", salt, ciphertext)

def test_same_plaintext_different_salts_gives_different_ciphertext() -> None:
    password = "master"
    plaintext = "secret"

    salt_a = vault_service.new_salt()
    salt_b = vault_service.new_salt()

    ct_a = vault_service.encrypt(password, salt_a, plaintext)
    ct_b = vault_service.encrypt(password, salt_b, plaintext)
    assert ct_a != ct_b


def test_verifier_check_ok() -> None:
    password = "master"
    salt = vault_service.new_salt()
    verifier = vault_service.build_verifier(password, salt)

    assert vault_service.check_verifier(password, salt, verifier) is True

def test_verifier_check_fail() -> None:
    password = "master"
    salt = vault_service.new_salt()
    verifier = vault_service.build_verifier(password, salt)
    assert vault_service.check_verifier("wrong-password", salt, verifier) is False
