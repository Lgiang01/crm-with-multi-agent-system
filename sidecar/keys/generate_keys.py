"""
CLI utility to generate Ed25519 keypair for Django worker and Sidecar.
"""

from pathlib import Path
from cryptography.hazmat.primitives.asymmetric import ed25519
from cryptography.hazmat.primitives import serialization


def generate_keypair(output_dir: Path):
    output_dir.mkdir(parents=True, exist_ok=True)
    priv_file = output_dir / "worker_ed25519.pem"
    pub_file = output_dir / "worker_ed25519.pub"

    private_key = ed25519.Ed25519PrivateKey.generate()
    public_key = private_key.public_key()

    priv_pem = private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    )
    pub_pem = public_key.public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    )

    priv_file.write_bytes(priv_pem)
    priv_file.chmod(0o600)  # restrictive permissions

    pub_file.write_bytes(pub_pem)
    pub_file.chmod(0o644)

    print(f"Generated Ed25519 keypair:\nPrivate: {priv_file}\nPublic:  {pub_file}")


if __name__ == "__main__":
    generate_keypair(Path(__file__).parent)
