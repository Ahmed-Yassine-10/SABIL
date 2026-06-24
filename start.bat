@echo off
REM ============================================================
REM  SABIL - Launch backend (FastAPI) + frontend (Vite) together
REM  Each runs in its own window. Close a window to stop it.
REM ============================================================
setlocal
set ROOT=%~dp0

echo.
echo  SABIL - Startup Acceleration ^& Business Intelligence for Launch
echo  --------------------------------------------------------------

REM ---- First-run setup: create venv + install deps if missing ----
if not exist "%ROOT%backend\.venv\Scripts\python.exe" (
    echo  [setup] Creating Python virtual environment...
    pushd "%ROOT%backend"
    python -m venv .venv
    .venv\Scripts\python.exe -m pip install --upgrade pip
    .venv\Scripts\python.exe -m pip install -r requirements.txt
    popd
)

if not exist "%ROOT%backend\.env" (
    echo  [setup] Creating backend\.env from template ^(add GEMINI_API_KEY to enable LLM^)...
    copy "%ROOT%backend\.env.example" "%ROOT%backend\.env" >nul
)

if not exist "%ROOT%frontend\node_modules" (
    echo  [setup] Installing frontend dependencies...
    pushd "%ROOT%frontend"
    call npm install
    popd
)

REM ---- Launch backend ----
echo  [run] Starting backend on http://localhost:8000  (docs at /docs)
start "SABIL Backend" cmd /k "cd /d "%ROOT%backend" && .venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000"

REM ---- Launch frontend ----
echo  [run] Starting frontend on http://localhost:5173
start "SABIL Frontend" cmd /k "cd /d "%ROOT%frontend" && npm run dev"

REM ---- Open the app in the browser ----
timeout /t 5 /nobreak >nul
start "" http://localhost:5173

echo.
echo  Both servers are starting in separate windows.
echo  Backend:  http://localhost:8000/docs
echo  Frontend: http://localhost:5173
echo.
endlocal
