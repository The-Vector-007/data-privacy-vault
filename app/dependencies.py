from .config import get_settings
from cryptography.fernet import Fernet
from functools import lru_cache
import redis

redis_client: redis.Redis | None = None

@lru_cache()
def get_redis_client() -> redis.Redis:
    if redis_client is None:
        raise RuntimeError("Redis client has not been initialized via lifespan!")
    return redis_client

def get_cipher() -> Fernet:
    settings = get_settings()
    return Fernet(settings.encryption_key.encode())