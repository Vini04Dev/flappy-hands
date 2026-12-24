@echo off
rem Abre o jogo. Na primeira vez, cria o ambiente e instala as bibliotecas.
cd /d "%~dp0"
if exist .venv\pronto goto jogar
echo Preparando o jogo, so na primeira vez...
python -m venv .venv || goto erro
.venv\Scripts\python -m pip install -q --disable-pip-version-check -r requirements.txt || goto erro
echo ok> .venv\pronto

:jogar
.venv\Scripts\python -m flappy %*
if not errorlevel 1 exit /b 0

:erro
echo.
echo O jogo nao abriu. Veja a mensagem acima.
pause
exit /b 1
