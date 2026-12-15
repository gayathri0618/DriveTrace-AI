<div align="center">
  <img src="./DriveTrace%20AI_%20Beyond%20the%20Crash.png" width="100%" alt="DriveTrace AI Banner">
</div>
<<<<<<< HEAD
=======

>>>>>>> fc38240 (Update README with complete installation, execution and testing guide)
# ⚡ DRIVETRACE AI

<div align="center">

### BEYOND THE CRASH — EVERY EVENT MATTERS

**An AI-Powered Vehicle Event Recording & Analysis System**

🚗 Multi-Vehicle Telemetry • 🧠 AI Incident Detection • ⚙️ QNX Recorder

![Status](https://img.shields.io/badge/PROJECT-AUTOMOTIVE_AI-00E5FF?style=for-the-badge)
![Platform](https://img.shields.io/badge/PLATFORM-QNX-8A2BE2?style=for-the-badge)
![Language](https://img.shields.io/badge/PYTHON-3.12-00E5FF?style=for-the-badge)
![Logging](https://img.shields.io/badge/LOGGING-SLOG2-FF00FF?style=for-the-badge)

</div>

---

## 🌌 ABOUT THE PROJECT

**DriveTrace AI** is an intelligent vehicle event recording and analysis system designed to monitor vehicle telemetry, identify abnormal driving events, and preserve important vehicle data.

Instead of recording only after an accident, DriveTrace AI aims to capture what happens **before, during, and after an event**.

Our goal is simple:

> Every vehicle event tells a story. DriveTrace AI helps preserve it.

---

## ⚡ KEY FEATURES

| Feature | Description |
|---|---|
| 🚘 Multi-Vehicle Simulation | Simulates telemetry from 8 vehicles |
| 📡 Live Telemetry | Transfers vehicle data through TCP |
<<<<<<< HEAD
| ⚙️ QNX Event Recorder | C-based vehicle telemetry recording |
| 📝 SLOG2 Logging | Records QNX runtime events and recorder diagnostics |
| 🧠 AI Analysis | Detects abnormal vehicle events |
| 💥 Incident Detection | Collision, harsh braking and sudden steering |
| ⏱️ Event Preservation | Preserves 10 seconds of pre-event and post-event telemetry |
| 🔐 SHA-256 | Generates event-file integrity checksums |
=======
| ⚙️ QNX Event Recorder | C-based vehicle telemetry recording and threshold-based incident detection |
| 📝 SLOG2 Logging | Records QNX runtime events and recorder diagnostics |
| 🧠 AI Analysis | Generates incident insights and explanations |
| 💥 Incident Detection | Suspected collision, harsh braking and sudden steering |
| ⏱️ Event Preservation | Preserves approximately 10 seconds of pre-event and post-event telemetry |
| 🔐 SHA-256 | Generates and verifies event-file integrity checksums |
| 🔄 Automatic Event Synchronization | Transfers completed incident files using SSH and SCP |
>>>>>>> fc38240 (Update README with complete installation, execution and testing guide)
| 📊 Dashboard | Visualizes vehicle data and incident history |

---

## 🏗️ SYSTEM ARCHITECTURE

```text
       VEHICLE SIMULATION
               |
<<<<<<< HEAD
               v
       PYTHON TELEMETRY
               |
          TCP / IP
               |
               v
        QNX C RECORDER
               |
        SLOG2 EVENT LOGGING
               |
       EVENT PRESERVATION
               |
       SHA-256 INTEGRITY CHECK
               |
               v
=======
       PYTHON TELEMETRY
               |
         TCP / IP : 9000
               |
               v
        QNX C RECORDER -----> SLOG2 EVENT LOGGING
               |
       EVENT PRESERVATION
               |
       SHA-256 CHECKSUM
               |
       AUTOMATIC EVENT SYNC
        SSH / SCP + VERIFY
               |
               v
       LOCAL INCIDENT FILES

>>>>>>> fc38240 (Update README with complete installation, execution and testing guide)
         AI ANALYSIS
               |
            GROQ AI
               |
               v
           SUPABASE
               |
               v
       DRIVETRACE DASHBOARD
```

<<<<<<< HEAD
=======
The recorder and synchronization service preserve verified QNX incident files. The AI and dashboard components provide analysis and visualization. Confirm the exact AI input files and database configuration in the current implementation before deploying the complete pipeline.

>>>>>>> fc38240 (Update README with complete installation, execution and testing guide)
---

## 🚨 INCIDENT DETECTION

DriveTrace AI analyses vehicle telemetry to identify:

<<<<<<< HEAD
- **POSSIBLE COLLISION** – Unusually high negative acceleration.
- **HARSH BRAKING** – Sudden deceleration with brake activation.
- **SUDDEN STEERING** – Unusually large steering angle.

Normal telemetry is also analysed to identify when no incident is detected.
=======
- **POSSIBLE COLLISION** – Acceleration ≤ −10 m/s².
- **HARSH BRAKING** – Acceleration ≤ −6 m/s² with brake activation.
- **SUDDEN STEERING** – Absolute steering angle ≥ 45°.

Normal telemetry is also analysed to identify when no incident is detected. These are simulated, threshold-based events, not confirmed real-world crashes.
>>>>>>> fc38240 (Update README with complete installation, execution and testing guide)

---

## 🛠️ TECHNOLOGY STACK

| Technology | Purpose |
|---|---|
<<<<<<< HEAD
| Python | Vehicle simulation and AI analysis |
=======
| Python | Vehicle simulation, event synchronization and AI analysis |
>>>>>>> fc38240 (Update README with complete installation, execution and testing guide)
| C | Vehicle event recorder |
| QNX Neutrino RTOS | Embedded real-time operating system |
| SLOG2 | QNX system logging and runtime event diagnostics |
| TCP/IP | Telemetry communication |
<<<<<<< HEAD
=======
| SSH / SCP | Automatic incident file transfer |
>>>>>>> fc38240 (Update README with complete installation, execution and testing guide)
| Groq API | AI-generated incident explanations |
| Supabase | Data storage |
| React + Vite | Dashboard interface |
| SHA-256 | Event data integrity |

---

## 📂 PROJECT STRUCTURE

```text
DriveTrace-AI/
│
├── dashboard/
│   └── Dashboard application
│
├── python/
│   ├── highway_simulator.py
│   ├── vehicle_simulator.py
<<<<<<< HEAD
=======
│   ├── event_sync.py
>>>>>>> fc38240 (Update README with complete installation, execution and testing guide)
│   └── ai_analysis.py
│
├── qnx/
│   └── recorder.c
│
├── sample_data/
│   ├── ai_analysis.csv
│   ├── incident_data.csv
│   ├── normal_data.csv
│   ├── sample.json
│   └── vehicle_data_scenarios.csv
│
└── README.md
```

---

## 🚀 GETTING STARTED

<<<<<<< HEAD
### Prerequisites

- Python 3.12
- Git
- Node.js and npm
- QNX SDP 8.0 environment
- Oracle VirtualBox (for QNX virtual machine)

### 1. Clone the repository

```bash
git clone https://github.com/gayathri0618/DriveTrace-AI.git
cd DriveTrace-AI
```

### 2. Python environment setup

```powershell
cd python
python -m venv venv
venv\Scripts\activate
```

Install the required Python dependencies for the project.

### 3. Configure environment variables

Configure the required credentials securely using environment variables.

- `GROQ_API_KEY` – Groq API key for AI-generated explanations.
- `VITE_SUPABASE_URL` – Supabase project URL.
- `VITE_SUPABASE_ANON_KEY` – Supabase public anon key.

Do not upload secret API keys or credentials to GitHub.

### 4. Start the QNX recorder

Build and run `recorder.c` inside the configured QNX SDP 8.0 environment.

The recorder uses TCP communication to receive vehicle telemetry and SLOG2 for QNX runtime logging.

Ensure that the QNX machine is reachable from the Python simulator and that the configured TCP port is accessible.

### 5. Run the vehicle simulator

Open a new terminal in the repository:

```powershell
cd DriveTrace-AI\python
venv\Scripts\activate
python highway_simulator.py
```

### 6. Run AI analysis

Open another terminal:

```powershell
cd DriveTrace-AI\python
venv\Scripts\activate
python ai_analysis.py
```

### 7. Run the dashboard

Open another terminal:

```powershell
cd DriveTrace-AI\dashboard
npm install
npm run dev
```

Open the dashboard in your browser:

```text
http://localhost:5173
```

=======
The following instructions use Windows PowerShell, CMD and a QNX x86_64 virtual machine. Clone the repository to your Desktop or adjust the paths to match your chosen location.

| Terminal | Prompt | Purpose |
|---|---|---|
| PowerShell | `PS C:\...>` | Python, Git, SSH and tests |
| CMD | `C:\...>` | QNX cross-compilation |
| QNX shell | `#` | QNX recorder and system logging |



### 1. Prerequisites

Install the following software before setting up the project.

| Software | Purpose | Download |
|---|---|---|
| Python 3.12 | Simulator, synchronization and AI analysis | [Download](https://www.python.org/downloads/) |
| Node.js LTS | React dashboard | [Download](https://nodejs.org/) |
| Git | Repository management | [Download](https://git-scm.com/downloads) |
| Visual Studio Code | Development environment | [Download](https://code.visualstudio.com/) |
| QNX Software Center | QNX SDP installation | [Download](https://www.qnx.com/) |
| QNX SDP 8.0 | Native C recorder development | [QNX Developer Portal](https://www.qnx.com/developers/) |
| Oracle VirtualBox | QNX virtual machine | [Download](https://www.virtualbox.org/) |

The project also requires a Groq API key and Supabase project credentials.

### 2. Clone the repository

Open Windows PowerShell.

```powershell
cd $HOME\Desktop
git clone https://github.com/gayathri0618/DriveTrace-AI.git
cd DriveTrace-AI
code .
```

### 3. Set up QNX SDP 8.0

Install QNX SDP 8.0 using QNX Software Center with a valid QNX development license.

Configure and start a QNX x86_64 virtual machine using VirtualBox.

Use a QNX target image with networking, SSH, writable `/data` storage and `slogger2` available.

The following guide assumes:

- QNX SDP installation: C:\QNX\qnx800

- QNX target architecture: x86_64

- VirtualBox network mode: NAT

Adjust the paths according to your installation.

The loopback port forwarding configuration below assumes the simulator and QNX VM run on the same Windows host. For a separate host, configure reachable addresses in the simulator and synchronization script instead.

### 4. Configure QNX network connectivity

Open VirtualBox and navigate to:

Virtual Machine → Settings → Network → Adapter 1 → NAT → Advanced → Port Forwarding

Add the following rules.

| Rule name | Protocol | Host IP | Host port | Guest port |
|---|---|---|---|---|
| QNX-qconn | TCP | 127.0.0.1 | 8000 | 8000 |
| QNX-SSH | TCP | 127.0.0.1 | 2222 | 22 |
| DriveTrace-TCP | TCP | 127.0.0.1 | 9000 | 9000 |

Set the guest IP according to the QNX VM configuration.

Inside the QNX terminal, verify the environment:

```sh
uname -a
ifconfig
pidin ar | grep sshd
pidin ar | grep slogger2
```

Ensure the SSH and SLOG2 services are running.

From Windows PowerShell, verify connectivity:

```powershell
Test-NetConnection 127.0.0.1 -Port 2222
```

Expected result:

```text
TcpTestSucceeded : True
```

Port 9000 can be tested after starting the recorder.

### 5. Configure SSH authentication

SSH authentication is required for automatic event synchronization between QNX and Windows.

Use this root SSH setup only on an isolated local development VM. Keep the forwarded SSH port bound to `127.0.0.1` and verify the host key on first connection. Use a passphrase-protected key.

In the QNX terminal, configure the root password if not already configured:

```sh
passwd root
```

In Windows PowerShell, generate an SSH key:

```powershell
ssh-keygen -t ed25519 -f "$env:USERPROFILE\.ssh\drivetrace_qnx" -C "DriveTrace-AI"
```

Connect to QNX:

```powershell
ssh -m hmac-sha2-512 -p 2222 root@127.0.0.1
```

Inside QNX:

```sh
mkdir -p /data/home/root/.ssh
chmod 700 /data/home/root/.ssh
exit
```

Transfer the public key from Windows:

```powershell
scp -o MACs=hmac-sha2-512 -P 2222 "$env:USERPROFILE\.ssh\drivetrace_qnx.pub" root@127.0.0.1:/data/home/root/.ssh/drivetrace_qnx.pub
```

Reconnect to QNX:

```powershell
ssh -m hmac-sha2-512 -p 2222 root@127.0.0.1
```

Inside QNX:

```sh
cat /data/home/root/.ssh/drivetrace_qnx.pub >> /data/home/root/.ssh/authorized_keys
chmod 600 /data/home/root/.ssh/authorized_keys
exit
```

Open PowerShell as Administrator:

```powershell
Set-Service -Name ssh-agent -StartupType Automatic
Start-Service ssh-agent
```

Add the SSH key from the Windows user account that generated it:

```powershell
ssh-add "$env:USERPROFILE\.ssh\drivetrace_qnx"
```

Verify passwordless authentication:

```powershell
ssh -o BatchMode=yes -o IdentitiesOnly=yes -i "$env:USERPROFILE\.ssh\drivetrace_qnx" -m hmac-sha2-512 -p 2222 root@127.0.0.1
```

Type `exit` in the QNX shell to return to PowerShell.

### 6. Compile the QNX native C recorder

Open Windows PowerShell.

```powershell
cd $HOME\Desktop\DriveTrace-AI
cmd
```

Run the following commands inside CMD:

```cmd
call "C:\QNX\qnx800\qnxsdp-env.bat"
qcc -Vgcc_ntox86_64 -Wall -Wextra qnx/recorder.c -o qnx/recorder -lsocket -lm -lcrypto -lslog2
```

Verify compilation:

```cmd
echo %ERRORLEVEL%
```

Expected output:

```text
0
```

Verify the compiled executable:

```cmd
dir qnx\recorder
```

Return to PowerShell:

```cmd
exit
```

### 7. Deploy the recorder to QNX

Connect to QNX:

Stop any existing recorder before replacing the executable. Run the Windows commands from the repository root.

```powershell
ssh -o BatchMode=yes -o IdentitiesOnly=yes -i "$env:USERPROFILE\.ssh\drivetrace_qnx" -m hmac-sha2-512 -p 2222 root@127.0.0.1
```

Create the required storage directory:

```sh
mkdir -p /data/drivetrace
exit
```

Transfer the compiled recorder:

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

### 8. Set up the Python environment

Open Windows PowerShell:

```powershell
cd $HOME\Desktop\DriveTrace-AI\python
```

Verify Python:

```powershell
python --version
```

Create a virtual environment:

```powershell
python -m venv venv
```

Activate the environment:

```powershell
.\venv\Scripts\Activate.ps1
```

If PowerShell blocks activation:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

Then activate again.

Install the required dependencies:

```powershell
python -m pip install --upgrade pip
python -m pip install python-dotenv groq pandas
```

If a requirements.txt file is available, install the dependencies listed in it:

```powershell
python -m pip install -r requirements.txt
```

### 9. Configure AI credentials

Create a .env file inside the python directory.

```powershell
New-Item -ItemType File -Path .env -ErrorAction SilentlyContinue
code .env
```

Configure the Groq API key:

```dotenv
GROQ_API_KEY=your_groq_api_key
```

Configure any additional Supabase environment variables required by ai_analysis.py.

Obtain the Groq API key from [Groq Console](https://console.groq.com/keys).

Never commit actual API keys or private credentials to GitHub.

### 10. Configure the React dashboard

Open another PowerShell terminal.

```powershell
cd $HOME\Desktop\DriveTrace-AI\dashboard
```

Install dependencies:

```powershell
npm install
```

Create the environment configuration file:

```powershell
New-Item -ItemType File -Path .env.local -ErrorAction SilentlyContinue
code .env.local
```

Add the Supabase credentials:

```dotenv
VITE_SUPABASE_URL=your_supabase_url
VITE_SUPABASE_ANON_KEY=your_supabase_anon_key
```

Obtain the credentials from your [Supabase project](https://supabase.com/dashboard).

Configure the database tables and access policies required by the project. Do not use a Supabase service-role key in the React frontend.

**Configuration note:** The exact backend Supabase variables and database schema are not specified in the setup guide. Check `ai_analysis.py` and the dashboard configuration for the required tables, policies and environment variables. The complete AI-to-dashboard setup has not been independently reproduced from a fresh clone.

---

## ▶️ RUN THE COMPLETE SYSTEM

Open six separate terminals and start the components in the following order.

### Terminal 1 – QNX native event recorder

Windows PowerShell:

```powershell
ssh -o BatchMode=yes -o IdentitiesOnly=yes -i "$env:USERPROFILE\.ssh\drivetrace_qnx" -m hmac-sha2-512 -p 2222 root@127.0.0.1
```

Inside QNX:

```sh
/data/drivetrace/recorder
```

Expected output includes:

```text
[SLOG2 READY] QNX system logging enabled

DriveTrace AI - QNX Multi-Vehicle Recorder

TCP server port: 9000
Supported vehicles: 8
Continuous recording: ENABLED
Smart event detection: ENABLED
Event preservation: ENABLED
Pre-event history: 10 seconds
Post-event capture: 10 seconds
Checksum: SHA-256
QNX SLOG2 logging: ENABLED

Waiting for vehicle simulator...
```

### Terminal 2 – Highway simulator

Windows PowerShell:

```powershell
cd $HOME\Desktop\DriveTrace-AI\python
.\venv\Scripts\Activate.ps1
python highway_simulator.py
```

The simulator displays eight independent vehicles and generates continuous vehicle telemetry.

### Terminal 3 – Automatic event synchronization

Windows PowerShell:

```powershell
cd $HOME\Desktop\DriveTrace-AI\python
.\venv\Scripts\Activate.ps1
python event_sync.py
```

This service automatically downloads completed incident recordings and their SHA-256 checksum files from QNX and verifies their integrity.

### Terminal 4 – AI analysis

Windows PowerShell:

```powershell
cd $HOME\Desktop\DriveTrace-AI\python
.\venv\Scripts\Activate.ps1
python ai_analysis.py
```

### Terminal 5 – React dashboard

Windows PowerShell:

```powershell
cd $HOME\Desktop\DriveTrace-AI\dashboard
npm run dev
```

Open the dashboard in a browser:

[http://localhost:5173](http://localhost:5173)

### Terminal 6 – QNX SLOG2 monitoring

Windows PowerShell:

```powershell
ssh -o BatchMode=yes -o IdentitiesOnly=yes -i "$env:USERPROFILE\.ssh\drivetrace_qnx" -m hmac-sha2-512 -p 2222 root@127.0.0.1
```

Inside QNX:

```sh
slog2info -b DriveTraceAI -w
```

This displays native QNX system logs, including recorder initialization, simulator connectivity, incident detection, event preservation and checksum generation.

---

## 🧪 TEST THE SYSTEM

### 12.1 Verify QNX recorder and TCP connectivity

Inside a separate QNX terminal:

```sh
uname -a
pidin ar | grep recorder
netstat -an | grep 9000
```

Verify that the TCP connection is established.

### 12.2 Verify continuous recording

Inside QNX:

```sh
ls -lh /data/drivetrace/recordings
wc -l /data/drivetrace/recordings/CAR-*_telemetry.csv
```

Repeat after ten seconds:

```sh
sleep 10
wc -l /data/drivetrace/recordings/CAR-*_telemetry.csv
```

The recorded line counts should increase for all eight vehicles.

View recent telemetry:

```sh
tail -n 5 /data/drivetrace/recordings/CAR-001_telemetry.csv
```

### 12.3 Test incident detection

Allow the highway simulator to run for at least 20 seconds before triggering incidents.

| Incident | Simulator action | Detection condition |
|---|---|---|
| Harsh Braking | Click Harsh Braking | Acceleration ≤ −6 m/s² and brake ON |
| Suspected Collision | Click Collision Impact | Acceleration ≤ −10 m/s² |
| Sudden Steering | Click Sudden Steering | Absolute steering angle ≥ 45° |

Trigger different incident types on different vehicles.

Allow at least 11 seconds after the final incident for recording completion.

### 12.4 Verify incident preservation

Inside QNX:

```sh
ls -lt /data/drivetrace/events
```

Completed incident recordings contain three stages.

`PRE_EVENT` → `EVENT` → `POST_EVENT`

Events with insufficient pre-event history or interrupted capture are marked as .incomplete.csv.

### 12.5 Verify automatic synchronization

In Windows PowerShell:

```powershell
cd $HOME\Desktop\DriveTrace-AI
Get-ChildItem .\sample_data\CAR-*.csv |
Sort-Object LastWriteTime -Descending |
Select-Object -First 5
```

Verify that the synchronization terminal reports successful downloads and checksum verification.

Use a newly generated event for the duration test; older sample recordings may use a different capture window.

### 12.6 Verify event recording duration

Windows PowerShell:

```powershell
$file = Get-ChildItem .\sample_data\CAR-*.csv |
Where-Object {$_.Name -notlike "*.incomplete.csv"} |
Sort-Object LastWriteTime -Descending |
Select-Object -First 1

if (-not $file) { throw "No completed incident CSV found. Trigger an incident and wait for synchronization." }

$rows = @(Import-Csv $file.FullName)

$pre = @($rows | Where-Object {$_.stage -eq "PRE_EVENT"})
$event = @($rows | Where-Object {$_.stage -eq "EVENT"})
$post = @($rows | Where-Object {$_.stage -eq "POST_EVENT"})

if ($pre.Count -gt 0 -and $event.Count -eq 1 -and $post.Count -gt 0) {

    $start = [DateTimeOffset]::Parse($pre[0].timestamp_utc)
    $incident = [DateTimeOffset]::Parse($event[0].timestamp_utc)
    $end = [DateTimeOffset]::Parse($post[-1].timestamp_utc)

    $preSeconds = ($incident - $start).TotalSeconds
    $postSeconds = ($end - $incident).TotalSeconds

    Write-Host "Pre-event: $preSeconds seconds"
    Write-Host "Post-event: $postSeconds seconds"

    if ($preSeconds -ge 9.5 -and $preSeconds -le 10.1 -and $postSeconds -ge 9.99 -and $postSeconds -le 10.5) {
        Write-Host "PASS" -ForegroundColor Green
    } else {
        Write-Host "FAIL" -ForegroundColor Red
    }
} else {
    Write-Host "FAIL: Missing event stages" -ForegroundColor Red
}
```

Expected result: approximately ten seconds of pre-event and post-event telemetry.

### 12.7 Verify SHA-256 integrity

Windows PowerShell:

```powershell
Get-ChildItem .\sample_data\CAR-*.csv |
Where-Object {$_.Name -notlike "*.incomplete.csv"} |
ForEach-Object {

    $hashFile = $_.FullName + ".sha256"

    if (Test-Path $hashFile) {

        $actual = (Get-FileHash $_.FullName -Algorithm SHA256).Hash
        $expected = (Get-Content $hashFile).Trim()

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

### 12.8 Verify native QNX SLOG2 logging

Inside QNX:

```sh
slog2info -b DriveTraceAI
```

For continuous monitoring:

```sh
slog2info -b DriveTraceAI -w
```

Verify logs for incident detection, event preservation, checksum generation and system errors.

### 12.9 Verify AI and dashboard integration

Open the React dashboard at [http://localhost:5173](http://localhost:5173).

Verify vehicle telemetry, incident records and AI-generated analysis using the implemented dashboard features.

---

## 🛑 STOP THE SYSTEM

Allow any active incident preservation to complete before stopping the components.

Stop the highway simulator, AI analysis, synchronization service, dashboard, SLOG2 monitoring and QNX recorder using Ctrl + C in their respective terminals.

Shut down the QNX VM safely when it is no longer required.

---

## 🔧 TROUBLESHOOTING

| Issue | Solution |
|---|---|
| qcc not recognized | Initialize qnxsdp-env.bat |
| recorder.c: No such file | Navigate to the project root before compilation |
| Get-ChildItem not recognized | Use PowerShell instead of CMD |
| Virtual environment missing | Run python -m venv venv |
| PowerShell activation blocked | Set execution policy for the current process |
| SSH connection refused | Check QNX VM, SSH service and port forwarding |
| Simulator connection failed | Check recorder execution and TCP port 9000 |
| Incomplete incident recording | Allow sufficient pre-event history and uninterrupted capture |
| SLOG2 registration failed | Verify slogger2 is running |
| Event synchronization failed | Verify SSH key authentication and file paths |
| AI analysis failed | Verify Groq API key and dependencies |
| Dashboard has no data | Verify Supabase credentials, schema, access policies and data flow |

---

## 🔒 SECURITY AND REPOSITORY MANAGEMENT

Do not commit sensitive credentials, private SSH keys, virtual environments or compiled binaries.

Recommended .gitignore entries:

```gitignore
.env
.env.local
venv/
__pycache__/
node_modules/
qnx/recorder
*.part
```

Preserve the original bytes of incident CSV files and checksum files to prevent line-ending conversions from invalidating SHA-256 verification.

Recommended .gitattributes entries:

```gitattributes
sample_data/*.csv -text
sample_data/*.sha256 -text
sample_data/recordings/*.csv -text
```

---

## ⚡ QUICK START – AFTER INITIAL SETUP

Once the installation, compilation, deployment and configuration are completed, users only need to run these components during subsequent sessions.

| Terminal | Command |
|---|---|
| QNX recorder | `/data/drivetrace/recorder` |
| Highway simulator | `python highway_simulator.py` |
| Event synchronization | `python event_sync.py` |
| AI analysis | `python ai_analysis.py` |
| React dashboard | `npm run dev` |
| SLOG2 monitoring | `slog2info -b DriveTraceAI -w` |

No need to reinstall dependencies or recompile the recorder every time. Recompile and redeploy only when the C source code changes.

>>>>>>> fc38240 (Update README with complete installation, execution and testing guide)
---

## 🎯 PROJECT VISION

DriveTrace AI aims to move beyond traditional vehicle event recording by combining:

- Embedded systems
- Automotive telemetry
- Artificial intelligence
- Event-based data preservation
- QNX system logging
- Vehicle monitoring dashboards

**Beyond the Crash. Every Event Matters.**

---

<div align="center">

### ⚡ DRIVETRACE AI

**ENGINEERED FOR EVERY EVENT.**

<<<<<<< HEAD
*Automotive & Mobility | QNX Global Hackathon*

=======
**Developed by Nisha T & Gayathri M**

*Automotive & Mobility | QNX Global Hackathon*

[GitHub Repository](https://github.com/gayathri0618/DriveTrace-AI)

>>>>>>> fc38240 (Update README with complete installation, execution and testing guide)
</div>
---

## 👥 CONTRIBUTORS

| Developer | Contribution |
|---|---|
| [Nisha T](https://github.com/Nisha-Thirumalai-Nambi) | QNX Recorder, Embedded Systems, TCP/IP, Event Preservation, SHA-256, SLOG2 and System Integration |
| [Gayathri M](https://github.com/gayathri0618) | Vehicle Simulation, AI Analysis, Supabase and React Dashboard |

## 🎬 PROJECT DEMONSTRATION

- [Demo Video](https://youtu.be/3OVQIucGy3I)
- [Devpost Submission](https://devpost.com/software/v2xguard)

---