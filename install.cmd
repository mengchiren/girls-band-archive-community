@echo off
setlocal
set "APP=%LOCALAPPDATA%\GirlsBandArchiveCommunity"
if not exist "%~dp0docs\index.html" goto fail
if not exist "%APP%" mkdir "%APP%"
copy /Y "%~dp0docs\index.html" "%APP%\index.html" >nul || goto fail
copy /Y "%~dp0LICENSE" "%APP%\LICENSE" >nul || goto fail
copy /Y "%~dp0THIRD_PARTY_LICENSES.txt" "%APP%\THIRD_PARTY_LICENSES.txt" >nul || goto fail
powershell.exe -NoProfile -NonInteractive -Command "$ErrorActionPreference='Stop'; $s=New-Object -ComObject WScript.Shell; $l=$s.CreateShortcut((Join-Path ([Environment]::GetFolderPath('DesktopDirectory')) 'Girls Band Archive Community.lnk')); $l.TargetPath=Join-Path $env:APP 'index.html'; $l.Save()" || goto fail
start "" "%APP%\index.html"
exit /b 0
:fail
echo Installation failed. Extract the whole archive and open docs\index.html instead.
pause
exit /b 1
