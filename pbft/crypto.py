import hashlib
from typing import Tuple

try:
    from ecdsa import SigningKey, VerifyingKey, NIST256p
except ImportError:
    SigningKey = None
    VerifyingKey = None
    NIST256p = None


def sha256(data: str) -> str:
    return hashlib.sha256(data.encode('utf-8')).hexdigest()


def generate_keypair() -> Tuple[SigningKey, VerifyingKey]:
    if SigningKey is None:
        raise RuntimeError("ECDSA library not installed. Please install 'ecdsa'.")
    sk = SigningKey.generate(curve=NIST256p)
    vk = sk.get_verifying_key()
    return sk, vk


def sign(sk: SigningKey, message: str) -> str:
    signature_bytes = sk.sign(message.encode('utf-8'))
    return signature_bytes.hex()


def verify(vk: VerifyingKey, message: str, signature_hex: str) -> bool:
    try:
        signature_bytes = bytes.fromhex(signature_hex)
        return vk.verify(signature_bytes, message.encode('utf-8'))
    except Exception:
        return False