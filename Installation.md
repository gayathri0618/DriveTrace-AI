# DriveTrace AI – Installation and Execution Guide

This guide describes the setup, configuration, execution and testing workflow for DriveTrace AI on Windows with a QNX SDP 8.0 virtual machine.

> **Important:** The commands below assume Windows PowerShell, QNX SDP 8.0, an x86_64 QNX target and VirtualBox NAT networking. Adjust paths and configuration to match your environment. Verify each QNX-specific command against your installed SDP and VM.

## 1. Prerequisites

Install the following software:

| Software | Purpose | Download |
|---|---|---|
| Python 3.12 | Simulator and AI analysis | [Python](https://www.python.org/downloads/) |
| Node.js LTS | React dashboard | [Node.js](https://nodejs.org/) |
| Git | Repository management | [Git](https://git-scm.com/downloads) |
| Visual Studio Code | Development environment | [VS Code](https://code.visualstudio.com/) |
| QNX Software Center | QNX installation | [QNX](https://www.qnx.com/) |
| QNX SDP 8.0 | Native C recorder development | [QNX Developer Portal](https://www.qnx.com/developers/) |
| Oracle VirtualBox | QNX virtual machine | [VirtualBox](https://www.virtualbox.org/) |

You will also need:
- A Groq API key.
- A Supabase project and the credentials required by the dashboard.

## 2. Clone the repository

Open Windows PowerShell:

```powershell
cd $HOME\Desktop
git clone https://github.com/gayathri0618/DriveTrace-AI.git
cd DriveTrace-AI
code .
```

## 3. Set up QNX SDP 8.0

1. Install QNX SDP 8.0 using QNX Software Center.
2. Ensure you have a valid QNX development license.
3. Configure a QNX x86_64 virtual machine using VirtualBox.
4. Start the QNX virtual machine.

The example configuration used in this guide is:

| Setting | Example |
|---|---|
| QNX SDP path | `C:\QNX\qnx800` |
| Target architecture | `x86_64` |
| VirtualBox network mode | NAT |

Your installation path may be different.

## 4. Configure QNX network connectivity

In VirtualBox, open:

**Virtual Machine → Settings → Network → Adapter 1 → NAT → Advanced → Port Forwarding**

Add the following TCP forwarding rules:

| Rule | Protocol | Host IP | Host port | Guest port |
|---|---|---|---:|---:|
| QNX-qconn | TCP | 127.0.0.1 | 8000 | 8000 |
| QNX-SSH | TCP | 127.0.0.1 | 2222 | 22 |
| DriveTrace-TCP | TCP | 127.0.0.1 | 9000 | 9000 |

If VirtualBox requires a Guest IP, enter the IP address assigned to the QNX VM. Confirm that the guest services are listening on the corresponding ports.

Inside the QNX terminal:

```sh
uname -a
ifconfig
pidin ar | grep sshd
pidin ar | grep slogger2
```

Check that the required SSH and SLOG2 services are available and running.

From Windows PowerShell, test SSH forwarding:

```powershell
Test-NetConnection 127.0.0.1 -Port 2222
```

Expected result:

```text
TcpTestSucceeded : True
```

Test port 9000 after starting the recorder.

## 5. Configure SSH authentication

SSH authentication is used by the synchronization service to transfer completed event recordings from QNX to Windows.

First, confirm the QNX root account and its home directory. Configure a password if required:

```sh
passwd root
```

In Windows PowerShell, generate an SSH key pair:

```powershell
ssh-keygen -t ed25519 -f "$env:USERPROFILE\.ssh\drivetrace_qnx" -C "DriveTrace-AI"
```

Connect to QNX:

```powershell
ssh -m hmac-sha2-512 -p 2222 root@127.0.0.1
```

Inside QNX, create the SSH directory:

```sh
mkdir -p /data/home/root/.ssh
chmod 700 /data/home/root/.ssh
exit
```

> Confirm that `/data/home/root` is the actual home directory used by the QNX root account. If it differs, use the correct path consistently in the following commands.

Transfer the public key:

```powershell
scp -o MACs=hmac-sha2-512 -P 2222 "$env:USERPROFILE\.ssh\drivetrace_qnx.pub" root@127.0.0.1:/data/home/root/.ssh/drivetrace_qnx.pub
```

Reconnect:

```powershell
ssh -m hmac-sha2-512 -p 2222 root@127.0.0.1
```

Inside QNX:

```sh
cat /data/home/root/.ssh/drivetrace_qnx.pub >> /data/home/root/.ssh/authorized_keys
chmod 600 /data/home/root/.ssh/authorized_keys
exit
```

In Windows PowerShell running as Administrator, enable the SSH agent:

```powershell
Set-Service -Name ssh-agent -StartupType Automatic
Start-Service ssh-agent
```

Add the private key:

```powershell
ssh-add "$env:USERPROFILE\.ssh\drivetrace_qnx"
```

Test passwordless authentication:

```powershell
ssh -o BatchMode=yes -o IdentitiesOnly=yes -i "$env:USERPROFILE\.ssh\drivetrace_qnx" -m hmac-sha2-512 -p 2222 root@127.0.0.1
```

## 6. Compile the QNX native C recorder

Open Windows PowerShell:

```powershell
cd $HOME\Desktop\DriveTrace-AI
cmd
```

Inside CMD, initialize the QNX environment:

```cmd
call "C:\QNX\qnx800\qnxsdp-env.bat"
```

Compile the recorder:

```cmd
qcc -Vgcc_ntox86_64 -Wall -Wextra qnx/recorder.c -o qnx/recorder -lsocket -lm -lcrypto -lslog2
```

Check the compiler exit code:

```cmd
echo %ERRORLEVEL%
```

A successful build should return:

```text
0
```

Check that the executable exists:

```cmd
dir qnx\recorder
```

> The compiler target and library flags must match the installed QNX SDP and the APIs used in `recorder.c`. Resolve any missing-library or target errors before continuing.

Return to PowerShell:

```cmd
exit
```

## 7. Deploy the recorder to QNX

Connect to QNX:

```powershell
ssh -o BatchMode=yes -o IdentitiesOnly=yes -i "$env:USERPROFILE\.ssh\drivetrace_qnx" -m hmac-sha2-512 -p 2222 root@127.0.0.1
```

Create the storage directory:

```sh
mkdir -p /data/drivetrace
exit
```

From the project root, transfer the compiled executable:

```powershell
scp -o MACs=hmac-sha2-512 -o BatchMode=yes -i "$env:USERPROFILE\.ssh\drivetrace_qnx" -P 2222 .\qnx\recorder root@127.0.0.1:/data/drivetrace/recorder
```

Reconnect to QNX:

```powershell
ssh -o BatchMode=yes -o IdentitiesOnly=yes -i "$env:USERPROFILE\.ssh\drivetrace_qnx" -m hmac-sha2-512 -p 2222 root@127.0.0.1
```

Grant execution permission:

```sh
chmod +x /data/drivetrace/recorder
exit
```

## 8. Set up the Python environment

Open Windows PowerShell:

```powershell
cd $HOME\Desktop\DriveTrace-AI\python
python --version
```

Create and activate a virtual environment:

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

If PowerShell blocks activation:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\venv\Scripts\Activate.ps1
```

Install the required packages:

```powershell
python -m pip install --upgrade pip
python -m pip install python-dotenv groq pandas
```

If the project contains a `requirements.txt` file, install its dependencies too:

```powershell
python -m pip install -r requirements.txt
```

## 9. Configure AI credentials

Create a `.env` file inside the `python` directory:

```powershell
New-Item -ItemType File -Path .env -ErrorAction SilentlyContinue
code .env
```

Add your Groq API key:

```env
GROQ_API_KEY=your_groq_api_key
```

Add any additional environment variables required by the actual Python code.

Get your API key from [Groq Console](https://console.groq.com/keys).

**Never commit actual API keys, passwords or private credentials to GitHub.**

## 10. Configure the React dashboard

Open another Windows PowerShell terminal:

```powershell
cd $HOME\Desktop\DriveTrace-AI\dashboard
npm install
```

Create the dashboard environment file:

```powershell
New-Item -ItemType File -Path .env.local -ErrorAction SilentlyContinue
code .env.local
```

Add the Supabase credentials:

```env
VITE_SUPABASE_URL=your_supabase_url
VITE_SUPABASE_ANON_KEY=your_supabase_anon_key
```

Get the credentials from your [Supabase project](https://supabase.com/dashboard).

Configure the database tables and access policies required by the dashboard implementation.

Do not expose a Supabase service-role key in frontend code.

## 11. Run the complete system

After initial setup, start the components in the following order. Use separate terminals for each process.

### Terminal 1 – QNX native event recorder

From Windows PowerShell:

```powershell
ssh -o BatchMode=yes -o IdentitiesOnly=yes -i "$env:USERPROFILE\.ssh\drivetrace_qnx" -m hmac-sha2-512 -p 2222 root@127.0.0.1
```

Inside QNX:

```sh
/data/drivetrace/recorder
```

Expected startup messages should indicate that the recorder has initialized, its TCP server is listening, and it is waiting for telemetry. Exact messages depend on the implementation.

### Terminal 2 – Highway simulator

```powershell
cd $HOME\Desktop\DriveTrace-AI\python
.\venv\Scripts\Activate.ps1
python highway_simulator.py
```

The simulator generates vehicle telemetry for the supported vehicles.

### Terminal 3 – Automatic event synchronization

```powershell
cd $HOME\Desktop\DriveTrace-AI\python
.\venv\Scripts\Activate.ps1
python event_sync.py
```

This service is intended to retrieve completed event recordings from QNX and verify their SHA-256 checksums.

Confirm that the script's SSH destination, remote paths and local output directory match your actual configuration.

### Terminal 4 – AI analysis

```powershell
cd $HOME\Desktop\DriveTrace-AI\python
.\venv\Scripts\Activate.ps1
python ai_analysis.py
```

The AI analysis process reads telemetry and generates incident explanations using the configured Groq API.

### Terminal 5 – React dashboard

```powershell
cd $HOME\Desktop\DriveTrace-AI\dashboard
npm run dev
```

Open:

http://localhost:5173

### Terminal 6 – QNX SLOG2 monitoring

Connect to QNX from Windows PowerShell:

```powershell
ssh -o BatchMode=yes -o IdentitiesOnly=yes -i "$env:USERPROFILE\.ssh\drivetrace_qnx" -m hmac-sha2-512 -p 2222 root@127.0.0.1
```

Inside QNX:

```sh
slog2info -b DriveTraceAI -w
```

This monitors the DriveTraceAI SLOG2 buffer, provided the recorder registers and writes to that buffer.

## 12. Test the system

### 12.1 Verify the QNX recorder and TCP port

Inside QNX:

```sh
uname -a
pidin ar | grep recorder
netstat -an | grep 9000
```

Confirm that the recorder process is running and that the TCP server is listening on the expected port.

### 12.2 Verify continuous recording

Inside QNX:

```sh
ls -lh /data/drivetrace/recordings
```

If the recorder creates one telemetry CSV per vehicle, check the line counts:

```sh
wc -l /data/drivetrace/recordings/CAR-*_telemetry.csv
```

Wait ten seconds:

```sh
sleep 10
wc -l /data/drivetrace/recordings/CAR-*_telemetry.csv
```

The line counts should increase while telemetry is being received.

View recent telemetry:

```sh
tail -n 5 /data/drivetrace/recordings/CAR-001_telemetry.csv
```

These paths and filenames must match the actual recorder output.

### 12.3 Test incident detection

Allow the simulator to generate normal telemetry before triggering incidents.

| Incident | Simulator action | Detection condition |
|---|---|---|
| Harsh Braking | Click Harsh Braking | Acceleration ≤ -6 m/s² and brake ON |
| Suspected Collision | Click Collision Impact | Acceleration ≤ -10 m/s² |
| Sudden Steering | Click Sudden Steering | Absolute steering angle ≥ 45° |

Trigger different incident types on different vehicles.

Allow sufficient time after the final incident for the recorder to complete its post-event capture.

### 12.4 Verify incident preservation

Inside QNX:

```sh
ls -lt /data/drivetrace/events
```

Check that completed incident recordings contain the expected pre-event, event and post-event stages.

Events with insufficient history or interrupted capture may be marked as incomplete, depending on the recorder implementation.

### 12.5 Verify automatic synchronization

In Windows PowerShell:

```powershell
cd $HOME\Desktop\DriveTrace-AI

Get-ChildItem .\sample_data\CAR-*.csv |
Sort-Object LastWriteTime -Descending |
Select-Object -First 5
```

Check the synchronization terminal for successful file transfers and checksum verification.

### 12.6 Verify event recording duration

The following example assumes that synchronized event CSV files contain the columns `stage` and `timestamp_utc`, and that the event file contains one `EVENT` row.

```powershell
$file = Get-ChildItem .\sample_data\CAR-*.csv |
Where-Object { $_.Name -notlike "*.incomplete.csv" } |
Sort-Object LastWriteTime -Descending |
Select-Object -First 1

if ($null -eq $file) {
    Write-Host "FAIL: No completed event CSV found"
} else {
    $rows = @(Import-Csv $file.FullName)

    $pre = @($rows | Where-Object { $_.stage -eq "PRE_EVENT" })
    $event = @($rows | Where-Object { $_.stage -eq "EVENT" })
    $post = @($rows | Where-Object { $_.stage -eq "POST_EVENT" })

    if ($pre.Count -gt 0 -and $event.Count -eq 1 -and $post.Count -gt 0) {
        $start = [DateTimeOffset]::Parse($pre[0].timestamp_utc)
        $incident = [DateTimeOffset]::Parse($event[0].timestamp_utc)
        $end = [DateTimeOffset]::Parse($post[-1].timestamp_utc)

        $preSeconds = ($incident - $start).TotalSeconds
        $postSeconds = ($end - $incident).TotalSeconds

        Write-Host "Pre-event: $preSeconds seconds"
        Write-Host "Post-event: $postSeconds seconds"

        if (
            $preSeconds -ge 9.5 -and $preSeconds -le 10.1 -and
            $postSeconds -ge 9.99 -and $postSeconds -le 10.5
        ) {
            Write-Host "PASS" -ForegroundColor Green
        } else {
            Write-Host "FAIL" -ForegroundColor Red
        }
    } else {
        Write-Host "FAIL: Missing event stages" -ForegroundColor Red
    }
}
```

Expected result: approximately ten seconds of pre-event and post-event telemetry, subject to the recorder's sampling interval and implementation.

### 12.7 Verify SHA-256 integrity

In Windows PowerShell:

```powershell
Get-ChildItem .\sample_data\CAR-*.csv |
Where-Object { $_.Name -notlike "*.incomplete.csv" } |
ForEach-Object {
    $hashFile = $_.FullName + ".sha256"

    if (Test-Path $hashFile) {
        $actual = (Get-FileHash $_.FullName -Algorithm SHA256).Hash
        $expected = (Get-Content $hashFile -Raw).Trim()

        if ($actual -eq $expected) {
            Write-Host "PASS: $($_.Name)" -ForegroundColor Green
        } else {
            Write-Host "FAIL: $($_.Name)" -ForegroundColor Red
        }
    } else {
        Write-Host "MISSING CHECKSUM: $($_.Name)" -ForegroundColor Yellow
    }
}
```

The checksum file must contain the SHA-256 hash of the exact CSV file bytes.

### 12.8 Verify native QNX SLOG2 logging

Inside QNX:

```sh
slog2info -b DriveTraceAI
```

For continuous monitoring:

```sh
slog2info -b DriveTraceAI -w
```

Check for recorder initialization, simulator connectivity, incident detection, event preservation and checksum messages, if these are implemented in the recorder.

### 12.9 Verify AI and dashboard integration

Open:

http://localhost:5173

Verify the dashboard features implemented in the project, including vehicle telemetry, incident records and AI-generated analysis.

Confirm that Supabase contains the expected data and that the dashboard is reading from the configured tables.

## 13. Stop the system

1. Allow active incident preservation to complete.
2. Stop the highway simulator.
3. Stop the event synchronization service.
4. Stop AI analysis.
5. Stop the dashboard.
6. Stop SLOG2 monitoring.
7. Stop the QNX recorder.

Use `Ctrl + C` in the relevant terminals where supported.

Shut down the QNX virtual machine safely when finished.

## 14. Troubleshooting

| Issue | Suggested check |
|---|---|
| `qcc` not recognized | Initialize `qnxsdp-env.bat` |
| `recorder.c` not found | Navigate to the repository root |
| `Get-ChildItem` not recognized | Use PowerShell, not CMD |
| Virtual environment missing | Run `python -m venv venv` |
| PowerShell activation blocked | Set execution policy for the current process |
| SSH connection refused | Check QNX VM, SSH service and port forwarding |
| Simulator connection failed | Check recorder execution and TCP port 9000 |
| Incomplete event recording | Check pre-event history and uninterrupted capture |
| SLOG2 registration failed | Check the QNX logging service and buffer registration |
| Event synchronization failed | Check SSH authentication and remote/local paths |
| AI analysis failed | Check Groq API key and Python dependencies |
| Dashboard has no data | Check Supabase credentials, schema, policies and data flow |

## 15. Security and repository management

Do not commit:
- `.env` or `.env.local` files containing credentials.
- Private SSH keys.
- Python virtual environments.
- `node_modules`.
- Compiled binaries.
- Temporary files.

Recommended `.gitignore` entries:

```gitignore
.env
.env.*
!.env.example
venv/
__pycache__/
*.py[cod]
node_modules/
qnx/recorder
*.part
```

Preserve the exact bytes of incident CSV files and their checksum files. Automatic line-ending conversion can invalidate SHA-256 checksums.

Recommended `.gitattributes` entries:

```gitattributes
sample_data/*.csv -text
sample_data/*.sha256 -text
sample_data/recordings/*.csv -text
```

## 16. Quick start – After initial setup

After the initial installation, configuration, compilation and deployment are complete, use the following commands for subsequent sessions.

| Component | Command |
|---|---|
| QNX recorder | `/data/drivetrace/recorder` |
| Highway simulator | `python highway_simulator.py` |
| Event synchronization | `python event_sync.py` |
| AI analysis | `python ai_analysis.py` |
| React dashboard | `npm run dev` |
| SLOG2 monitoring | `slog2info -b DriveTraceAI -w` |

Activate the Python virtual environment before running the Python scripts.

**Dependencies do not need to be reinstalled and the QNX recorder does not need to be recompiled for every session.** Recompile and redeploy the recorder when its C source code changes.

---

**DriveTrace AI – Beyond the Crash. Every Event Matters.**
