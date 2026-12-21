@echo off
rem Lance la chaine ETL et garde une trace dans output\etl.log
cd /d "%~dp0"
set PYTHONIOENCODING=utf-8
.venv\Scripts\python.exe etl\main.py >> output\etl.log 2>&1
exit /b %errorlevel%
