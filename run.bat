@echo off
rem Translate config from stdin to XML file: run.bat -o out.xml < examples\physics_lab.conf
python "%~dp0src\main.py" %*
