@echo off
cd /d "d:\Weiblocks\complex_agentic_project\backend"
python -m uvicorn app.main:app --host localhost --port 8001
