# 1. Standard Library Imports
from contextlib import asynccontextmanager

# 2. Third-Party Imports
from cryptography.fernet import Fernet
from fastapi import Depends, FastAPI, HTTPException, status
from pyfpe_ff3 import FF3Cipher
import redis

# 3. Local Application Imports (grouped by module)
from . import dependencies
from .config import get_settings
from .dependencies import get_redis_client, get_fpe_cipher
from .models import DetokenizationResponse, Request, TokenizationResponse
from .utils import decrypt_fpe, encrypt_fpe, generate_random_string, sha256_encryption

@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    dependencies.redis_client = redis.Redis(
        host=settings.redis_host,
        port=settings.redis_port,
        decode_responses=True
    )
    yield

    if dependencies.redis_client:
        dependencies.redis_client.close()

app = FastAPI(title="Data Privacy Vault", lifespan=lifespan)

#key - id, value - dict[token_to_original, original_to_token]
vault: dict[str, tuple[dict[str, str], dict[str, str]]] = {}

@app.post("/tokenize-redis", status_code=status.HTTP_201_CREATED)
async def tokenize_redis(
    req: Request,
    cipher: FF3Cipher = Depends(get_fpe_cipher),
    r: redis.Redis = Depends(get_redis_client)
) -> TokenizationResponse:

    redis_token_key = f"vault:token:{req.id}"
    redis_original_key = f"vault:original:{req.id}"

    ans = {}

    for k, original_value in req.data.items():
        lookup_key = sha256_encryption(original_value)
        if(r.hexists(redis_original_key, lookup_key)):
            old_token = r.hget(redis_original_key, lookup_key)
            r.hdel(redis_token_key, old_token)

        token = generate_random_string(original_value)
        encrypted_original = encrypt_fpe(original_value, cipher)
        r.hset(redis_token_key, mapping={token : encrypted_original})
        r.hset(redis_original_key, mapping={lookup_key : token})
        ans[k] = token

    return TokenizationResponse(id=req.id, data=ans)

@app.post("/detokenize-redis")
async def detokenize_redis(
    req: Request,
    cipher: FF3Cipher = Depends(get_fpe_cipher),
    r: redis.Redis = Depends(get_redis_client)
) -> DetokenizationResponse:

    redis_token_key = f"vault:token:{req.id}"
    redis_original_key = f"vault:original:{req.id}"

    if not r.exists(redis_token_key) or not r.exists(redis_original_key):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="given data was not tokenized")

    ans = {}
    for k, token in req.data.items():
        encrypted_value = r.hget(redis_token_key, token)
        if encrypted_value:
            ans[k] = {
                "found": True,
                "value": decrypt_fpe(encrypted_value, cipher)
            }
        else:
            ans[k] = {
                "found": False,
                "value": ""
            }

    return DetokenizationResponse(id=req.id, data=ans)
    

@app.post("/tokenize", status_code=status.HTTP_201_CREATED)
async def tokenize(request: Request) -> TokenizationResponse:

    if request.id not in vault:
        vault[request.id] = ({}, {})

    from_token, from_original = vault[request.id]
    ans = {}

    for k, value in request.data.items():
        if value in from_original:
            old_token = from_original[value]
            from_token.pop(old_token, None)

        token = generate_random_string(value)
        from_token[token] = value
        from_original[value] = token
        ans[k] = token

    return TokenizationResponse(id=request.id, data=ans)

@app.post("/detokenize")
def detokenize(request: Request) -> DetokenizationResponse:

    if request.id not in vault:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="given data was not tokenized")

    from_token, _ = vault[request.id]
    ans = {
        k: {"found": token in from_token, "value": from_token.get(token, "")}
        for k, token in request.data.items()
    }
    return DetokenizationResponse(id=request.id, data=ans)
        





    
