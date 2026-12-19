@echo off
cd /d "%~dp0Release-NMS-Server"
REM Fork fix (FORK_FIXES.md F21): find CMake instead of assuming the VS 2026 ("18")
REM install path. Tries VS 2026, then VS 2022 (the README toolchain), then PATH.
REM This rebuilds the existing Build folder, whose generator build_server.bat chose.
set "CMAKE_EXE=%ProgramFiles%\Microsoft Visual Studio\18\Community\Common7\IDE\CommonExtensions\Microsoft\CMake\CMake\bin\cmake.exe"
if not exist "%CMAKE_EXE%" set "CMAKE_EXE=%ProgramFiles%\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\CMake\CMake\bin\cmake.exe"
if not exist "%CMAKE_EXE%" set "CMAKE_EXE=cmake"
"%CMAKE_EXE%" --build Build --config Release
if errorlevel 1 exit /b 1

REM The zone/world processes read patch_RoF2.conf from the directory they run in, not
REM from utils\patches. Copy it on every successful build so a newly added opcode can
REM never resolve to 0x0000 because the runtime copy is stale.
copy /Y "utils\patches\patch_RoF2.conf" "Build\bin\Release\patch_RoF2.conf" >nul