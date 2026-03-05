@echo off
echo Installing dependencies...
pip install -r requirements.txt --quiet
echo.
echo Launching QR Code Maker...
python main.py
pause
