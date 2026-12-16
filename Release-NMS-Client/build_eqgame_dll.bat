@echo off
cd /d "%~dp0"
REM Fork fix (FORK_FIXES.md F21): find MSBuild instead of assuming the VS 2026 ("18")
REM install path. Tries VS 2026, then VS 2022, then PATH. The v143 toolset below is
REM VS 2022's: MSBuild from VS 2026 builds this only if its MSVC v143 build tools
REM component is installed. Tested only with the README's VS 2022 toolchain.
set "MSBUILD_EXE=%ProgramFiles%\Microsoft Visual Studio\18\Community\MSBuild\Current\Bin\MSBuild.exe"
if not exist "%MSBUILD_EXE%" set "MSBUILD_EXE=%ProgramFiles%\Microsoft Visual Studio\2022\Community\MSBuild\Current\Bin\MSBuild.exe"
if not exist "%MSBUILD_EXE%" set "MSBUILD_EXE=msbuild"
"%MSBUILD_EXE%" eqgame_dll.sln /p:Configuration=Release /p:Platform=Win32 /p:WindowsTargetPlatformVersion=10.0.19041.0 /p:PlatformToolset=v143 /m /v:m /nologo
