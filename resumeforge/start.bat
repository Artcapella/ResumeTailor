@echo off
title ResumeTailor

:: Start backend
start "ResumeTailor Backend" cmd /k "cd /d "%~dp0backend" && uvicorn api.main:app --host 127.0.0.1 --port 8000 --reload"

:: Give backend a moment to start
timeout /t 3 /nobreak >nul

:: Start frontend
start "ResumeTailor Frontend" cmd /k "cd /d "%~dp0frontend" && npm run dev"

:: Open browser after another moment
timeout /t 3 /nobreak >nul
start http://localhost:5173
