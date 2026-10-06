from fastapi import FastAPI, status, HTTPException
from .models import Request, TokenizationResponse, DetokenizationResponse
from .utils import generate_random_string

app = FastAPI(title="Data Privacy Vault")

#key - id, value - dict[token_to_original, original_to_token]
vault: dict[str, tuple[dict[str, str], dict[str, str]]] = {}

@app.post("/tokenize", status_code=status.HTTP_201_CREATED)
def tokenize(request: Request) -> TokenizationResponse:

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
        





    
