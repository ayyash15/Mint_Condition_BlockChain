# TerraLedger Backend (FastAPI)

```powershell
cd backend
python -m venv .venv; .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
pytest -q                      # commitment test vectors
uvicorn app.main:app --reload  # http://localhost:8000/health
```
