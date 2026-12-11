@echo off
chcp 65001 >nul
title BLACK CHANNEL - Running
color 0A

echo ========================================
echo        BLACK CHANNEL Launcher
echo ========================================
echo.

:menu
echo [1] - Запустить бота (обычный режим)
echo [2] - Запустить в виртуальном окружении
echo [3] - Проверить зависимости
echo [4] - Перезапустить бота
echo [5] - Выход
echo.
set /p choice="Выберите действие [1-5]: "

if "%choice%"=="1" goto run_normal
if "%choice%"=="2" goto run_venv
if "%choice%"=="3" goto check_deps
if "%choice%"=="4" goto restart
if "%choice%"=="5" goto exit
echo Неверный выбор! Попробуйте снова.
echo.
goto menu

:run_normal
echo.
echo Запуск бота в обычном режиме...
echo.
python main.py
if errorlevel 1 (
    echo.
    echo Ошибка при запуске бота!
    echo Проверьте:
    echo - Наличие файла main.py
    echo - Установлены ли зависимости (install_dependencies.bat)
    echo - Наличие файла .env с BOT_TOKEN
)
echo.
echo Бот завершил работу.
pause
goto menu

:run_venv
echo.
echo Запуск бота в виртуальном окружении...
if not exist "venv\Scripts\activate.bat" (
    echo.
    echo Виртуальное окружение не найдено!
    echo Сначала создайте его через install_dependencies.bat
    pause
    goto menu
)
call venv\Scripts\activate.bat
echo Виртуальное окружение активировано
echo.
python main.py
if errorlevel 1 (
    echo.
    echo Ошибка при запуске бота!
)
echo.
echo Бот завершил работу.
pause
goto menu

:check_deps
echo.
echo Проверка зависимостей...
echo.
python -c "
try:
    import discord
    import aiosqlite
    import dotenv
    print('Все основные библиотеки установлены')
    print(f'   discord.py: {discord.__version__}')
except ImportError as e:
    print(f'Отсутствует библиотека: {e.name}')
    print('   Запустите install_dependencies.bat')
except Exception as e:
    print(f'Ошибка проверки: {e}')
"
echo.
pause
goto menu

:restart
echo.
echo Перезапуск бота...
echo.
:restart_loop
python main.py
if errorlevel 1 (
    echo.
    echo Ошибка при запуске бота!
    echo Перезапуск через 10 секунд...
    timeout /t 10 >nul
) else (
    echo.
    echo Бот завершил работу.
    set /p restart="Перезапустить? (y/n): "
    if /i "%restart%"=="y" goto restart_loop
)
goto menu

:exit
echo.
echo Выход...
timeout /t 1 >nul
exit
