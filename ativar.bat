@echo off
title Logística Painel

cd /d "%~dp0"

set PYTHON=.venv\Scripts\python.exe
set DJANGO_SETTINGS_MODULE=config.settings.local

if not exist ".venv\Scripts\python.exe" (
    echo [1/4] Criando ambiente virtual...
    python -m venv .venv
    if errorlevel 1 ( echo ERRO: Falha ao criar venv. & pause & exit /b 1 )
) else (
    echo [1/4] Ambiente virtual encontrado.
)

echo [2/4] Instalando dependencias...
%PYTHON% -m pip install -r requirements\local.txt -q --disable-pip-version-check
if errorlevel 1 ( echo ERRO: Falha ao instalar dependencias. & pause & exit /b 1 )

echo [3/4] Aplicando migracoes...
%PYTHON% manage.py migrate
if errorlevel 1 (
    %PYTHON% manage.py makemigrations tenants accounts wallet payments freight tracking
    %PYTHON% manage.py migrate
)

if not exist ".seeded" (
    echo [4/4] Inserindo dados de exemplo...
    %PYTHON% manage.py seed_data
    echo seeded > .seeded
) else (
    echo [4/4] Dados de exemplo ja existem.
)

echo.
echo ============================================
echo  Servidor: http://127.0.0.1:8000
echo.
echo  Logins de teste:
echo   maria.santos@email.com   / senha123
echo   joao.oliveira@email.com  / senha123
echo   ana.lima@email.com       / senha123
echo.
echo  Pressione Ctrl+C para encerrar
echo ============================================
echo.

%PYTHON% manage.py runserver

pause
