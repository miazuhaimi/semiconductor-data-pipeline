@echo off
cd /d "%~dp0"
call venv\Scripts\activate.bat
python src\pipeline.py >> logs\pipeline.log 2>&1