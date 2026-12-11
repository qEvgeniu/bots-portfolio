@echo off
chcp 65001
title BLACK AUTH
color 0A
echo ===============================================
echo    BLACK AUTH
echo ===============================================
echo.

echo.
echo Проверка библиотек...
pip show discord.py >nul 2>&1
if errorlevel 1 (
    echo Библиотека discord.py не установлена!
    echo Запустите install.bat для установки библиотек
    pause
    exit /b 1
)

pip show python-dotenv >nul 2>&1
if errorlevel 1 (
    echo Библиотека python-dotenv не установлена!
    echo Запустите install.bat для установки библиотек
    pause
    exit /b 1
)

echo.
echo Проверка файлов...
if not exist "main.py" (
    echo Файл main.py не найден!
    echo Убедитесь что все файлы бота в этой папке
    pause
    exit /b 1
)

if not exist ".env" (
    echo Файл .env не найден!
    echo Создайте файл .env с вашим токеном бота
)

echo.
echo Запуск бота...
echo %date% %time%
echo ===============================================
echo.

:: Запуск бота на Python 3.11
py -3.11 main.py

echo.
echo ===============================================
echo Бот завершил работу
echo %date% %time%
echo.
pause
