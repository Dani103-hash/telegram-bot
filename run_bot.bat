@echo off
cd /d "C:\Users\HP\telegram-bot"
:restart
echo [%date% %time%] Starting Telegram bot...
".\venv\Scripts\python.exe" -m bot.main
echo [%date% %time%] Bot crashed. Restarting in 5 seconds...
timeout /t 5 /nobreak >nul
goto restart
