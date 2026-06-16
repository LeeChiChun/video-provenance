@echo off
setlocal

set IPFS=C:\Users\user\Desktop\kubo\ipfs.exe
set BASE=C:\Users\user\Desktop\ipfs_nodes

echo ============================================================
echo  Video Provenance - IPFS Node Setup  (run once)
echo ============================================================
echo.

REM ── node0  API:5001  GW:8080  Swarm:4001 ────────────────────
echo [1/5] Initializing node0  (API:5001 / GW:8080 / Swarm:4001)
mkdir "%BASE%\node0" 2>nul
set IPFS_PATH=%BASE%\node0
"%IPFS%" init 2>nul || echo        already initialized, skipping init
"%IPFS%" config Addresses.API     /ip4/127.0.0.1/tcp/5001
"%IPFS%" config Addresses.Gateway /ip4/127.0.0.1/tcp/8080
"%IPFS%" config --json Addresses.Swarm "[\"/ip4/0.0.0.0/tcp/4001\",\"/ip6/::/tcp/4001\"]"
"%IPFS%" bootstrap rm --all

REM ── node1  API:5002  GW:8081  Swarm:4002 ────────────────────
echo [2/5] Initializing node1  (API:5002 / GW:8081 / Swarm:4002)
mkdir "%BASE%\node1" 2>nul
set IPFS_PATH=%BASE%\node1
"%IPFS%" init 2>nul || echo        already initialized, skipping init
"%IPFS%" config Addresses.API     /ip4/127.0.0.1/tcp/5002
"%IPFS%" config Addresses.Gateway /ip4/127.0.0.1/tcp/8081
"%IPFS%" config --json Addresses.Swarm "[\"/ip4/0.0.0.0/tcp/4002\",\"/ip6/::/tcp/4002\"]"
"%IPFS%" bootstrap rm --all

REM ── node2  API:5003  GW:8082  Swarm:4003 ────────────────────
echo [3/5] Initializing node2  (API:5003 / GW:8082 / Swarm:4003)
mkdir "%BASE%\node2" 2>nul
set IPFS_PATH=%BASE%\node2
"%IPFS%" init 2>nul || echo        already initialized, skipping init
"%IPFS%" config Addresses.API     /ip4/127.0.0.1/tcp/5003
"%IPFS%" config Addresses.Gateway /ip4/127.0.0.1/tcp/8082
"%IPFS%" config --json Addresses.Swarm "[\"/ip4/0.0.0.0/tcp/4003\",\"/ip6/::/tcp/4003\"]"
"%IPFS%" bootstrap rm --all

REM ── node3  API:5004  GW:8083  Swarm:4004 ────────────────────
echo [4/5] Initializing node3  (API:5004 / GW:8083 / Swarm:4004)
mkdir "%BASE%\node3" 2>nul
set IPFS_PATH=%BASE%\node3
"%IPFS%" init 2>nul || echo        already initialized, skipping init
"%IPFS%" config Addresses.API     /ip4/127.0.0.1/tcp/5004
"%IPFS%" config Addresses.Gateway /ip4/127.0.0.1/tcp/8083
"%IPFS%" config --json Addresses.Swarm "[\"/ip4/0.0.0.0/tcp/4004\",\"/ip6/::/tcp/4004\"]"
"%IPFS%" bootstrap rm --all

REM ── node4  API:5005  GW:8084  Swarm:4005 ────────────────────
echo [5/5] Initializing node4  (API:5005 / GW:8084 / Swarm:4005)
mkdir "%BASE%\node4" 2>nul
set IPFS_PATH=%BASE%\node4
"%IPFS%" init 2>nul || echo        already initialized, skipping init
"%IPFS%" config Addresses.API     /ip4/127.0.0.1/tcp/5005
"%IPFS%" config Addresses.Gateway /ip4/127.0.0.1/tcp/8084
"%IPFS%" config --json Addresses.Swarm "[\"/ip4/0.0.0.0/tcp/4005\",\"/ip6/::/tcp/4005\"]"
"%IPFS%" bootstrap rm --all

echo.
echo ============================================================
echo  Collecting Peer IDs...
echo ============================================================

set IPFS_PATH=%BASE%\node0
for /f %%p in ('%IPFS% config Identity.PeerID') do set PEER0=%%p

set IPFS_PATH=%BASE%\node1
for /f %%p in ('%IPFS% config Identity.PeerID') do set PEER1=%%p

set IPFS_PATH=%BASE%\node2
for /f %%p in ('%IPFS% config Identity.PeerID') do set PEER2=%%p

set IPFS_PATH=%BASE%\node3
for /f %%p in ('%IPFS% config Identity.PeerID') do set PEER3=%%p

set IPFS_PATH=%BASE%\node4
for /f %%p in ('%IPFS% config Identity.PeerID') do set PEER4=%%p

echo   node0: %PEER0%
echo   node1: %PEER1%
echo   node2: %PEER2%
echo   node3: %PEER3%
echo   node4: %PEER4%

echo.
echo ============================================================
echo  Configuring static peering (full mesh)...
echo ============================================================

REM node0 peers with 1,2,3,4
set IPFS_PATH=%BASE%\node0
"%IPFS%" config --json Peering.Peers "[{\"ID\":\"%PEER1%\",\"Addrs\":[\"/ip4/127.0.0.1/tcp/4002\"]},{\"ID\":\"%PEER2%\",\"Addrs\":[\"/ip4/127.0.0.1/tcp/4003\"]},{\"ID\":\"%PEER3%\",\"Addrs\":[\"/ip4/127.0.0.1/tcp/4004\"]},{\"ID\":\"%PEER4%\",\"Addrs\":[\"/ip4/127.0.0.1/tcp/4005\"]}]"
echo   node0 peering configured

REM node1 peers with 0,2,3,4
set IPFS_PATH=%BASE%\node1
"%IPFS%" config --json Peering.Peers "[{\"ID\":\"%PEER0%\",\"Addrs\":[\"/ip4/127.0.0.1/tcp/4001\"]},{\"ID\":\"%PEER2%\",\"Addrs\":[\"/ip4/127.0.0.1/tcp/4003\"]},{\"ID\":\"%PEER3%\",\"Addrs\":[\"/ip4/127.0.0.1/tcp/4004\"]},{\"ID\":\"%PEER4%\",\"Addrs\":[\"/ip4/127.0.0.1/tcp/4005\"]}]"
echo   node1 peering configured

REM node2 peers with 0,1,3,4
set IPFS_PATH=%BASE%\node2
"%IPFS%" config --json Peering.Peers "[{\"ID\":\"%PEER0%\",\"Addrs\":[\"/ip4/127.0.0.1/tcp/4001\"]},{\"ID\":\"%PEER1%\",\"Addrs\":[\"/ip4/127.0.0.1/tcp/4002\"]},{\"ID\":\"%PEER3%\",\"Addrs\":[\"/ip4/127.0.0.1/tcp/4004\"]},{\"ID\":\"%PEER4%\",\"Addrs\":[\"/ip4/127.0.0.1/tcp/4005\"]}]"
echo   node2 peering configured

REM node3 peers with 0,1,2,4
set IPFS_PATH=%BASE%\node3
"%IPFS%" config --json Peering.Peers "[{\"ID\":\"%PEER0%\",\"Addrs\":[\"/ip4/127.0.0.1/tcp/4001\"]},{\"ID\":\"%PEER1%\",\"Addrs\":[\"/ip4/127.0.0.1/tcp/4002\"]},{\"ID\":\"%PEER2%\",\"Addrs\":[\"/ip4/127.0.0.1/tcp/4003\"]},{\"ID\":\"%PEER4%\",\"Addrs\":[\"/ip4/127.0.0.1/tcp/4005\"]}]"
echo   node3 peering configured

REM node4 peers with 0,1,2,3
set IPFS_PATH=%BASE%\node4
"%IPFS%" config --json Peering.Peers "[{\"ID\":\"%PEER0%\",\"Addrs\":[\"/ip4/127.0.0.1/tcp/4001\"]},{\"ID\":\"%PEER1%\",\"Addrs\":[\"/ip4/127.0.0.1/tcp/4002\"]},{\"ID\":\"%PEER2%\",\"Addrs\":[\"/ip4/127.0.0.1/tcp/4003\"]},{\"ID\":\"%PEER3%\",\"Addrs\":[\"/ip4/127.0.0.1/tcp/4004\"]}]"
echo   node4 peering configured

echo.
echo ============================================================
echo  Setup complete!
echo  Next: run start_ipfs_nodes.bat to start all daemons.
echo  Nodes will auto-peer with each other on startup.
echo ============================================================
echo.
pause
