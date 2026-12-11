@echo off
chcp 1251 >nul
echo Установка библиотек для бота...
python -m pip install -r requirements.txt
echo Библиотеки установлены!
pause
