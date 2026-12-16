@echo off
cd /d "%~dp0Release-NMS-Server"
REM Fork fix (FORK_FIXES.md F21): find CMake instead of assuming the VS 2026 ("18")
REM install path. Tries VS 2026, then VS 2022 (the README toolchain), then PATH.
REM Where CMake is found does not change what the build needs: the generator
REM below is VS 2022's, so Visual Studio 2022 or its Build Tools (C++ workload)
REM must be installed even when CMake comes from VS 2026. Tested only with the
REM README's VS 2022 toolchain.
set "CMAKE_EXE=%ProgramFiles%\Microsoft Visual Studio\18\Community\Common7\IDE\CommonExtensions\Microsoft\CMake\CMake\bin\cmake.exe"
if not exist "%CMAKE_EXE%" set "CMAKE_EXE=%ProgramFiles%\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\CMake\CMake\bin\cmake.exe"
if not exist "%CMAKE_EXE%" set "CMAKE_EXE=cmake"
"%CMAKE_EXE%" -S . -B Build -G "Visual Studio 17 2022" -A x64 -DEQEMU_BUILD_LOGIN=ON
if errorlevel 1 echo CMake could not configure with the "Visual Studio 17 2022" generator. This build needs Visual Studio 2022 or its Build Tools with the C++ workload, as the README says.
if errorlevel 1 exit /b 1
"%CMAKE_EXE%" --build Build --config Release