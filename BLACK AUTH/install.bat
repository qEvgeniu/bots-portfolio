@echo off
chcp 65001
title Установка библиотек для BLACK AUTH
echo ===============================================
echo    Установка необходимых библиотек
echo ===============================================
echo.

echo Проверка версии Python...
python --version
if errorlevel 1 (
    echo Python не найден! Установите Python 3.11
    pause
    exit /b 1
)

echo.
echo Установка библиотек...
echo.

echo 1. Установка discord.py...
pip install discord.py==2.3.2
if errorlevel 1 (
    echo Ошибка установки discord.py
    pause
    exit /b 1
)

echo.
echo 2. Установка python-dotenv...
pip install python-dotenv==1.0.0
if errorlevel 1 (
    echo Ошибка установки python-dotenv
    pause
    exit /b 1
)

echo.
echo Все библиотеки успешно установлены!
echo.
echo Список установленных пакетов:
pip list | findstr "discord python-dotenv"

echo.
echo Библиотеки готовы к работе!
pause
