@echo off
rem Double-click to open the Playroom. Builds the games the first time, then opens your browser.
cd /d "%~dp0"
where uv >nul 2>nul || (echo Please install uv first: https://docs.astral.sh/uv/ & pause & exit /b 1)
if not exist frontend\dist\index.html (
  echo Building the games for the first time...
  where npm >nul 2>nul || (echo Please install Node.js first: https://nodejs.org & pause & exit /b 1)
  pushd frontend
  call npm install --no-fund --no-audit || (popd & pause & exit /b 1)
  call npm run build || (popd & pause & exit /b 1)
  popd
)
uv run --project backend playroom
