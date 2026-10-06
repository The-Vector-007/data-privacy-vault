from pydantic import BaseModel

class Request(BaseModel):
    id: str
    data: dict[str, str]

class TokenizationResponse(BaseModel):
    id: str
    data: dict[str, str]

class DetokenizationResponse(BaseModel):
    id: str
    data: dict[str, dict[str, str | bool]]