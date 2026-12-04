@echo off
rem ============================================================
rem  RAIDEN 640-423-20 OTC WIP - Server Launcher (silent)
rem  This .bat only hands off to start_wip_server_silent.vbs,
rem  which starts Python with no console window, then opens
rem  the dashboard at http://localhost:8080
rem
rem  NOTE: a .bat always flashes a console for a split second.
rem  For a truly windowless launch, double-click the shortcut
rem  "RAIDEN WIP Server.lnk" or start_wip_server_silent.vbs.
rem ============================================================
cd /d "%~dp0"
start "" wscript.exe //nologo "%~dp0start_wip_server_silent.vbs"
exit /b 0
