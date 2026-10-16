# 🔐 Data Privacy Vault

![Python](https://img.shields.io/badge/python-3.12%2B-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![Redis](https://img.shields.io/badge/Redis-DC382D?logo=redis&logoColor=white)
![uv](https://img.shields.io/badge/managed%20with-uv-DE5FE9)

A small **tokenization vault** built with FastAPI. Send it sensitive values (card numbers, SSNs, names, emails) and it returns random, length-preserving **tokens** that downstream systems can store freely. Only the vault can turn a token back into the original value.

## ✨ Features

- **Tokenize / detokenize** arbitrary key–value payloads, grouped under an `id`.
- **Length-preserving tokens**: each token is a random alphanumeric string the same length as the original.
- **Two storage backends**
  - **Redis** (`/tokenize-redis`, `/detokenize-redis`): originals are encrypted with **FF3 format-preserving encryption** before they are stored, and the reverse index is keyed by a **SHA-256 hash**, so Redis never holds a plaintext value.
  - **In-memory** (`/tokenize`, `/detokenize`): a plain Python dict, useful for quick demos. Data is lost on restart.
- **Token rotation**: tokenizing the same value again issues a new token and invalidates the old one.
- Interactive OpenAPI docs at `/docs`.

## 🧠 How it works

```mermaid
flowchart LR
    C[Client] -- "{id, data}" --> API[FastAPI vault]
    API -- "random token" --> C
    API -- "token → FF3(original)" --> R1[("vault:token:{id}")]
    API -- "sha256(original) → token" --> R2[("vault:original:{id}")]
```

The Redis backend keeps two hashes per `id`:

| Redis key              | Field              | Value                       | Used for                           |
| ---------------------- | ------------------ | --------------------------- | ---------------------------------- |
| `vault:token:{id}`     | token              | FF3-encrypted original      | Detokenization                     |
| `vault:original:{id}`  | `sha256(original)` | token                       | Finding and revoking a value's old token |

## 🚀 Getting started

### Prerequisites

- Python **3.12+** and [uv](https://docs.astral.sh/uv/)
- A running Redis instance (only needed for the `-redis` endpoints)

### 1. Install

```sh
git clone https://github.com/The-Vector-007/data-privacy-vault.git
cd data-privacy-vault
uv sync
```

### 2. Configure

Create a `.env` file in the project root. It is git-ignored.

```dotenv
ENCRYPTION_KEY=<fernet key>
FPE_KEY=<hex key>
FPE_TWEAK=<hex tweak>
REDIS_HOST=localhost
REDIS_PORT=6379
```

| Variable         | Required | Description                                                     |
| ---------------- | -------- | --------------------------------------------------------------- |
| `ENCRYPTION_KEY` | ✅       | Fernet key (url-safe base64, 32 bytes)                          |
| `FPE_KEY`        | ✅       | FF3 key, hex-encoded: 128, 192, or 256 bits (32/48/64 hex chars) |
| `FPE_TWEAK`      | ✅       | FF3 tweak, hex-encoded: 56 or 64 bits (14 or 16 hex chars)       |
| `REDIS_HOST`     |          | Defaults to `localhost`                                         |
| `REDIS_PORT`     |          | Defaults to `6379`                                              |

Generate the keys:

```sh
uv run python -c "from cryptography.fernet import Fernet; print('ENCRYPTION_KEY=' + Fernet.generate_key().decode())"
uv run python -c "import secrets; print('FPE_KEY=' + secrets.token_hex(16))"
uv run python -c "import secrets; print('FPE_TWEAK=' + secrets.token_hex(7))"
```

### 3. Run

```sh
docker run -d --name vault-redis -p 6379:6379 redis   # or use an existing Redis
uv run fastapi dev app/main.py
```

The API is now at <http://localhost:8000>, with interactive docs at <http://localhost:8000/docs>.

## 📡 API

Every endpoint takes the same request body:

```json
{
  "id": "customer-42",
  "data": { "field_name": "value", "...": "..." }
}
```

| Method | Path                | Backend   | Success | Description                    |
| ------ | ------------------- | --------- | ------- | ------------------------------ |
| POST   | `/tokenize-redis`   | Redis     | `201`   | Replace values with tokens     |
| POST   | `/detokenize-redis` | Redis     | `200`   | Resolve tokens back to values  |
| POST   | `/tokenize`         | In-memory | `201`   | Replace values with tokens     |
| POST   | `/detokenize`       | In-memory | `200`   | Resolve tokens back to values  |

### Tokenize

```sh
curl -X POST http://localhost:8000/tokenize-redis \
  -H "Content-Type: application/json" \
  -d '{"id": "customer-42", "data": {"card": "4111111111111111", "ssn": "123456789"}}'
```

```json
{
  "id": "customer-42",
  "data": { "card": "k3Jd9QpZ2mXa7LwB", "ssn": "Ab4kZ9qPx" }
}
```

### Detokenize

```sh
curl -X POST http://localhost:8000/detokenize-redis \
  -H "Content-Type: application/json" \
  -d '{"id": "customer-42", "data": {"card": "k3Jd9QpZ2mXa7LwB", "ssn": "notARealToken"}}'
```

```json
{
  "id": "customer-42",
  "data": {
    "card": { "found": true,  "value": "4111111111111111" },
    "ssn":  { "found": false, "value": "" }
  }
}
```

If nothing has ever been tokenized under the given `id`, detokenize returns `404 {"detail": "given data was not tokenized"}`.

## 🗂️ Project structure

```text
app/
├── main.py          # FastAPI app, lifespan (Redis connection), routes
├── config.py        # Settings loaded from env / .env (pydantic-settings)
├── dependencies.py  # Redis client, Fernet and FF3 cipher providers
├── models.py        # Request / response schemas
└── utils.py         # Token generation, hashing, encrypt/decrypt helpers
tests/
└── test_health.py
```

## 🧪 Testing

```sh
uv run pytest
```

> **Note:** `tests/test_health.py` targets a `/health` route that the app doesn't currently define, so it fails until that route is added back.

## ⚠️ Known limitations

This is a learning project, not a production vault:

- **FF3 alphabet**: the cipher uses radix 62 (`0-9a-zA-Z`). Values with other characters (`@`, `.`, spaces) don't round-trip correctly through the Redis backend. For example, `john@example.com` comes back as `johnZdxampleZbom`. Single-character values are rejected.
- **Token randomness**: tokens come from Python's `random` module rather than `secrets`, and nothing checks for collisions.
- **In-memory backend**: not shared across workers, and lost on restart.
- **No authentication** on any endpoint.

## 👤 Author

**Ajay Singh** · [@The-Vector-007](https://github.com/The-Vector-007)
