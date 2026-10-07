from .config import get_settings
from cryptography.fernet import Fernet
from functools import lru_cache
from pyfpe_ff3 import FF3Cipher
import redis

redis_client: redis.Redis | None = None

@lru_cache()
def get_redis_client() -> redis.Redis:
    if redis_client is None:
        raise RuntimeError("Redis client has not been initialized via lifespan!")
    return redis_client

@lru_cache()
def get_cipher() -> Fernet:
    settings = get_settings()
    return Fernet(settings.encryption_key.encode())

@lru_cache()
def get_fpe_cipher() -> FF3Cipher:
    settings = get_settings()
    # Initialize the FPE cipher with your configured key and tweak
    return FF3Cipher(
        settings.fpe_key, 
        settings.fpe_tweak, 
        radix=62, 
        allow_small_domain=True
    )