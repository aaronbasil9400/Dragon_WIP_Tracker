@echo off
rem Launch the Dragon product selector, or pass a Tesla part number.
rem Example: start_wip_server.bat 630-036-30
start "" wscript.exe //nologo "%~dp0start_wip_server_silent.vbs" %*
