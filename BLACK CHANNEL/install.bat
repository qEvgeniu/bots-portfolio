@echo off
chcp 65001 >nul
title BLACK CHANNEL - Install Dependencies
color 0A

echo ========================================
echo    BLACK CHANNEL - Install Dependencies
echo ========================================
echo.

:menu
echo [1] - Обычная установка библиотек
echo [2] - Создать виртуальное окружение и установить
echo [3] - Обновить библиотеки
echo [4] - Показать установленные библиотеки
echo [5] - Выход
echo.
set /p choice="Выберите действие [1-5]: "

if "%choice%"=="1" goto normal_install
if "%choice%"=="2" goto venv_install
if "%choice%"=="3" goto update_libs
if "%choice%"=="4" goto show_libs
if "%choice%"=="5" goto exit
echo Неверный выбор! Попробуйте снова.
echo.
goto menu

:normal_install
echo.
echo Установка библиотек...
echo.
pip install -r requirements.txt
if errorlevel 1 (
    echo.
    echo Ошибка при установке библиотек!
    echo Проверьте наличие файла requirements.txt
) else (
    echo.
    echo Библиотеки успешно установлены!
)
pause
goto menu

:venv_install
echo.
echo Создание виртуального окружения...
python -m venv venv
if errorlevel 1 (
    echo.
    echo Ошибка при создании виртуального окружения!
    echo Убедитесь, что Python установлен и добавлен в PATH
    pause
    exit /b 1
)
echo Виртуальное окружение создано!
echo.
echo Активация и установка библиотек...
call venv\Scripts\activate.bat
pip install --upgrade pip
pip install -r requirements.txt
if errorlevel 1 (
    echo.
    echo Ошибка при установке библиотек в виртуальное окружение!
) else (
    echo.
    echo Библиотеки успешно установлены в виртуальное окружение!
    echo.
    echo Для запуска бота используйте: run_bot.bat
)
pause
goto menu

:update_libs
echo.
echo Обновление библиотек...
pip install --upgrade -r requirements.txt
if errorlevel 1 (
    echo.
    echo Ошибка при обновлении библиотек!
) else (
    echo.
    echo Библиотеки успешно обновлены!
)
pause
goto menu

:show_libs
echo.
echo Установленные библиотеки:
echo ========================
pip list
echo.
pause
goto menu

:exit
echo.
echo Выход...
timeout /t 1 >nul
exit
