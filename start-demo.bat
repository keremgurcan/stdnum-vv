@echo off
rem Starts the presentation demo from anywhere: double-click this file.
rem It moves to the project folder itself, so there is no "cd" to forget.
cd /d "%~dp0"
powershell -NoLogo -NoExit -ExecutionPolicy Bypass -File "%~dp0presentation\demo.ps1"
