@echo off
setlocal

set IPFS=C:\Users\user\Desktop\kubo\ipfs.exe
set BASE=C:\Users\user\Desktop\ipfs_nodes

echo ============================================================
echo  Video Provenance - Starting IPFS Daemons
echo ============================================================
echo.

REM ── Start all daemons in background ─────────────────────────

echo Starting node0  (API:5001 / GW:8080 / Swarm:4001)
set IPFS_PATH=%BASE%\node0
start /B "" cmd /C "%IPFS% daemon --migrate=true >> %BASE%\node0\daemon.log 2>&1"

echo Starting node1  (API:5002 / GW:8081 / Swarm:4002)
set IPFS_PATH=%BASE%\node1
start /B "" cmd /C "%IPFS% daemon --migrate=true >> %BASE%\node1\daemon.log 2>&1"

echo Starting node2  (API:5003 / GW:8082 / Swarm:4003)
set IPFS_PATH=%BASE%\node2
start /B "" cmd /C "%IPFS% daemon --migrate=true >> %BASE%\node2\daemon.log 2>&1"

echo Starting node3  (API:5004 / GW:8083 / Swarm:4004)
set IPFS_PATH=%BASE%\node3
start /B "" cmd /C "%IPFS% daemon --migrate=true >> %BASE%\node3\daemon.log 2>&1"

echo Starting node4  (API:5005 / GW:8084 / Swarm:4005)
set IPFS_PATH=%BASE%\node4
start /B "" cmd /C "%IPFS% daemon --migrate=true >> %BASE%\node4\daemon.log 2>&1"

echo.
echo Waiting for daemons to come up (12s)...
timeout /t 12 /nobreak >nul

echo.
echo ============================================================
echo  API Status Check
echo ============================================================

%IPFS% --api /ip4/127.0.0.1/tcp/5001 id >nul 2>&1
if %errorlevel%==0 (echo [OK]   node0  API:5001) else (echo [FAIL] node0  API:5001  -- check %BASE%\node0\daemon.log)

%IPFS% --api /ip4/127.0.0.1/tcp/5002 id >nul 2>&1
if %errorlevel%==0 (echo [OK]   node1  API:5002) else (echo [FAIL] node1  API:5002  -- check %BASE%\node1\daemon.log)

%IPFS% --api /ip4/127.0.0.1/tcp/5003 id >nul 2>&1
if %errorlevel%==0 (echo [OK]   node2  API:5003) else (echo [FAIL] node2  API:5003  -- check %BASE%\node2\daemon.log)

%IPFS% --api /ip4/127.0.0.1/tcp/5004 id >nul 2>&1
if %errorlevel%==0 (echo [OK]   node3  API:5004) else (echo [FAIL] node3  API:5004  -- check %BASE%\node3\daemon.log)

%IPFS% --api /ip4/127.0.0.1/tcp/5005 id >nul 2>&1
if %errorlevel%==0 (echo [OK]   node4  API:5005) else (echo [FAIL] node4  API:5005  -- check %BASE%\node4\daemon.log)

echo.
echo ============================================================
echo  All daemons running in background.
echo  Logs: %BASE%\nodeX\daemon.log
echo  To stop all: taskkill /IM ipfs.exe /F
echo ============================================================
echo.
