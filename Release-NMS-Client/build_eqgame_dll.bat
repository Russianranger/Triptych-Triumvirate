@echo off
setlocal
cd /d "%~dp0" || exit /b 1
REM Fork fix (FORK_FIXES.md F21): find MSBuild instead of assuming the VS 2026 ("18")
REM install path. Tries VS 2026, then VS 2022, then PATH. The v143 toolset below is
REM VS 2022's: MSBuild from VS 2026 builds this only if its MSVC v143 build tools
REM component is installed. Tested only with the README's VS 2022 toolchain.
set "MSBUILD_EXE=%ProgramFiles%\Microsoft Visual Studio\18\Community\MSBuild\Current\Bin\MSBuild.exe"
if not exist "%MSBUILD_EXE%" set "MSBUILD_EXE=%ProgramFiles%\Microsoft Visual Studio\2022\Community\MSBuild\Current\Bin\MSBuild.exe"
if not exist "%MSBUILD_EXE%" set "MSBUILD_EXE=msbuild"
rem MSBuild checks the v143 toolset and resolves the installed Windows 10 SDK.
rem A separate output directory keeps a stale DLL from passing verification.
set "STAGE=%~dp0Release\build-%RANDOM%-%RANDOM%"
mkdir "%STAGE%" || exit /b 1
"%MSBUILD_EXE%" eqgame_dll.sln /t:Rebuild /p:Configuration=Release /p:Platform=Win32 /p:WindowsTargetPlatformVersion=10.0 /p:PlatformToolset=v143 "/p:OutDir=%STAGE%\\" /m /v:m /nologo
if errorlevel 1 (
    echo ERROR: Verify Visual Studio C++ v143 and an installed Windows 10 SDK.
    exit /b 1
)
if not exist "%STAGE%\dinput8.dll" exit /b 1
for %%F in ("%STAGE%\dinput8.dll") do if %%~zF EQU 0 exit /b 1
copy /Y "%STAGE%\dinput8.dll" "Release\dinput8.dll" >nul || exit /b 1
copy /Y "%STAGE%\dinput8.dll" "ClientFiles\dinput8.dll" >nul || exit /b 1
fc /b "%STAGE%\dinput8.dll" "ClientFiles\dinput8.dll" >nul || exit /b 1
echo Built and verified ClientFiles\dinput8.dll
exit /b 0
