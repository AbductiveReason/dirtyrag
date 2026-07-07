"""Key management for per-tenant encryption and cryptographic erasure demos."""


import os
import sqlite3

from cryptography.hazmat.primitives.ciphers.aead import AESGCM


def generate_tenant_key(tenant_id: str) -> bytes:
    """Generate a random AES-256 key for a tenant."""
    return AESGCM.generate_key(bit_length=256)


def encrypt_chunk(data: bytes, key: bytes) -> bytes:
    """AES-256-GCM encrypt. Returns nonce (12 bytes) || ciphertext."""
    nonce = os.urandom(12)
    ct = AESGCM(key).encrypt(nonce, data, None)
    return nonce + ct


def decrypt_chunk(data: bytes, key: bytes) -> bytes:
    """Decrypt AES-256-GCM. Expects nonce (12 bytes) || ciphertext."""
    nonce, ct = data[:12], data[12:]
    return AESGCM(key).decrypt(nonce, ct, None)


def store_tenant_key(db: sqlite3.Connection, tenant_id: str, key: bytes) -> None:
    db.execute(
        "INSERT OR REPLACE INTO tenant_keys (tenant_id, encryption_key) VALUES (?, ?)",
        (tenant_id, key.hex()),
    )
    db.commit()


def get_tenant_key(db: sqlite3.Connection, tenant_id: str) -> bytes | None:
    row = db.execute(
        "SELECT encryption_key FROM tenant_keys WHERE tenant_id = ?", (tenant_id,)
    ).fetchone()
    if row is None:
        return None
    return bytes.fromhex(row[0])


def delete_tenant_key(db: sqlite3.Connection, tenant_id: str) -> None:
    """Delete a tenant's key. Makes their encrypted data permanently unrecoverable."""
    db.execute("DELETE FROM tenant_keys WHERE tenant_id = ?", (tenant_id,))
    db.commit()
