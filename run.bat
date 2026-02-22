@echo off
echo ===================================================
echo 🖐️ Starting Project Kinesis: Sign Language AI...
echo ===================================================

if not exist "venv" (
    echo [*] Creating safe virtual environment using Python 3.11...
    py -3.11 -m venv venv
)

echo [*] Activating virtual environment...
call venv\Scripts\activate.bat

echo [*] Installing dependencies...
pip install -r requirements.txt

echo [*] Launching the Application...
streamlit run app.py

pause