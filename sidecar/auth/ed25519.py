"""
Ed25519 cryptographic key loader and verification utility.
Uses cryptography library to load and format Ed25519 public keys.
"""

from pathlib import Path
from typing import Union
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ed25519


def load_ed25519_public_key(source: Union[str, Path, bytes]) -> ed25519.Ed25519PublicKey:
    """
    Load an Ed25519 public key from a file path, PEM string, or raw PEM bytes.
    """
    if isinstance(source, (str, Path)):
        path = Path(source)
        if path.is_file():
            pem_bytes = path.read_bytes()
        elif isinstance(source, str) and "BEGIN PUBLIC KEY" in source:
            pem_bytes = source.encode("utf-8")
        else:
            raise FileNotFoundError(f"Ed25519 public key file not found: {source}")
    elif isinstance(source, bytes):
        pem_bytes = source
    else:
        raise TypeError(f"Unsupported key source type: {type(source)}")

    public_key = serialization.load_pem_public_key(pem_bytes)
    if not isinstance(public_key, ed25519.Ed25519PublicKey):
        raise ValueError("Provided key is not an Ed25519 public key")

    return public_key


def public_key_to_pem(public_key: ed25519.Ed25519PublicKey) -> bytes:
    """Export an Ed25519 public key to PEM bytes."""
    return public_key.public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    )
