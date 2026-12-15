<div align="center">
  <img src="https://github.com/gayathri0618/DriveTrace-AI/raw/main/drivetracebanner.png" width="100%" alt="DriveTrace AI Banner">
</div>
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
| ⚙️ QNX Event Recorder | C-based vehicle telemetry recording |
| 📝 SLOG2 Logging | Records QNX runtime events and recorder diagnostics |
| 🧠 AI Analysis | Detects abnormal vehicle events |
| 💥 Incident Detection | Collision, harsh braking and sudden steering |
| ⏱️ Event Preservation | Preserves 10 seconds of pre-event and post-event telemetry |
| 🔐 SHA-256 | Generates event-file integrity checksums |
| 📊 Dashboard | Visualizes vehicle data and incident history |

---

## 🏗️ SYSTEM ARCHITECTURE

```text
       VEHICLE SIMULATION
               |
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

---

## 🚨 INCIDENT DETECTION

DriveTrace AI analyses vehicle telemetry to identify:

- **POSSIBLE COLLISION** – Unusually high negative acceleration.
- **HARSH BRAKING** – Sudden deceleration with brake activation.
- **SUDDEN STEERING** – Unusually large steering angle.

Normal telemetry is also analysed to identify when no incident is detected.

---

## 🛠️ TECHNOLOGY STACK

| Technology | Purpose |
|---|---|
| Python | Vehicle simulation and AI analysis |
| C | Vehicle event recorder |
| QNX Neutrino RTOS | Embedded real-time operating system |
| SLOG2 | QNX system logging and runtime event diagnostics |
| TCP/IP | Telemetry communication |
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

*Automotive & Mobility | QNX Global Hackathon*

</div>
