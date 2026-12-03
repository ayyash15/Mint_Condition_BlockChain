# TerraLedger Backend (FastAPI)

## Run everything (Docker Desktop)
```powershell
cd D:\blockchain
docker compose up --build
```
- API + interactive docs: http://localhost:8000/docs
- MinIO console: http://localhost:9001 (minioadmin / minioadmin)
- Seeded test login: `notary@terraledger.test` / `ChangeMe123!`

The blockchain service runs separately. Set `CHAIN_SERVICE_URL` and `CHAIN_SERVICE_KEY`
(same value as its `SERVICE_KEY`) in a root `.env` file; until then anchoring returns 502, everything else works.

## Run tests (no Docker needed)
```powershell
cd backend
python -m venv .venv; .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
pytest -q
```
