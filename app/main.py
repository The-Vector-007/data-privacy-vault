from fastapi import FastAPI

app = FastAPI(title="Data Privacy Vault")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
