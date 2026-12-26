@echo off
cd /d "%~dp0"
yt_web\Scripts\python.exe -m streamlit run app.py --server.address localhost --browser.gatherUsageStats false
if errorlevel 1 pause