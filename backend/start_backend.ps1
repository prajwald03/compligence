# start_backend.ps1
$env:GOOGLE_API_KEY = $env:GOOGLE_API_KEY
..\venv\Scripts\python.exe -m uvicorn main:app --reload --host 0.0.0.0 --port 8000
