@echo off
rem Build pcshot.exe with MSVC.  Usage: build.bat <path to chocolate-doom source checkout>
rem Run from a "x64 Native Tools" prompt (or call vcvars64.bat first).
setlocal
set CHOCO=%~1
if "%CHOCO%"=="" (echo usage: build.bat CHOCOLATE_DOOM_DIR & exit /b 1)
set S=%CHOCO%\src
cd /d %~dp0
if not exist obj mkdir obj
set FILES=
for %%f in ("%S%\doom\*.c") do if /i not "%%~nxf"=="d_main.c" call set FILES=%%FILES%% "%%f"
for %%f in (d_event d_mode deh_io deh_main deh_mapping deh_str deh_text m_bbox m_cheat m_controls m_fixed m_misc memio tables v_video w_wad w_file w_file_stdc w_file_win32 w_main w_merge z_zone sha1 w_checksum m_argv p_rejectpad) do call set FILES=%%FILES%% "%S%\%%f.c"
cl /nologo /O2 /w /MP /D_CRT_SECURE_NO_WARNINGS /I fake /I "%S%" /I "%S%\doom" /Fo:obj\ /Fe:pcshot.exe %FILES% stubs.c pcshot.c
