import base64
import typing

from cryptography.hazmat.primitives.asymmetric import rsa, padding
from cryptography.hazmat.primitives import serialization, hashes
from cryptography.fernet import Fernet, InvalidToken

from app.sevices.exceptions import *


def generate_sha256(password: str) -> bytes:
    digest = hashes.Hash(hashes.SHA256())
    digest.update(password.encode('utf-8'))
    return base64.urlsafe_b64encode(digest.finalize())


def generate_pairs_PEM_RSA() -> typing.Tuple[bytes, bytes]:
    # Генерируем ключи RSA
    private_key = rsa.generate_private_key(
        public_exponent=65537,
        key_size=1024,
    )

    # Сериализуем приватный ключ в формат PEM
    private_key_pem = private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption()
    )

    # Сериализуем публичный ключ в формат PEM
    public_key_pem = private_key.public_key().public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    )

    return public_key_pem, private_key_pem


def encrypt_private_key(private_key: bytes, master_password: str) -> bytes:
    return Fernet(generate_sha256(master_password)).encrypt(private_key)


def decrypt_private_key(private_key: bytes, master_password: str) -> bytes:
    try:
        return Fernet(generate_sha256(master_password)).decrypt(private_key)
    except (ValueError, InvalidToken):
        raise InvalidMasterPassword


# Функция для зашифровки пароля с использованием открытого ключа
def encrypt_password(password, public_key_pem):
    public_key = serialization.load_pem_public_key(public_key_pem)
    encrypted_password = public_key.encrypt(
        password.encode(),
        padding.OAEP(
            mgf=padding.MGF1(algorithm=hashes.SHA256()),
            algorithm=hashes.SHA256(),
            label=None
        )
    )
    return base64.b64encode(encrypted_password)


# Функция для дешифровки пароля с использованием закрытого ключа
def decrypt_password(encrypted_password, private_key_pem):
    private_key = serialization.load_pem_private_key(private_key_pem, password=None)
    encrypted_password = base64.b64decode(encrypted_password)
    decrypted_password = private_key.decrypt(
        encrypted_password,
        padding.OAEP(
            mgf=padding.MGF1(algorithm=hashes.SHA256()),
            algorithm=hashes.SHA256(),
            label=None
        )
    )
    return decrypted_password.decode()
