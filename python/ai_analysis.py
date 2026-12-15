# DriveTrace AI - Incident Analysis Module

import csv
import os
from pathlib import Path
from collections import defaultdict

from dotenv import load_dotenv
from groq import Groq
from supabase import create_client

# ---------------- PATHS ----------------

SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPT_DIR.parent
DATA_DIR = PROJECT_ROOT / "sample_data"
DATA_DIR.mkdir(parents=True, exist_ok=True)

INPUT_FILE = DATA_DIR / "vehicle_data_scenarios.csv"
NORMAL_FILE = DATA_DIR / "normal_data.csv"
INCIDENT_FILE = DATA_DIR / "incident_data.csv"
ANALYSIS_FILE = DATA_DIR / "ai_analysis.csv"

# ---------------- API CONNECTIONS ----------------

load_dotenv(PROJECT_ROOT / ".env")

groq_key = os.getenv("GROQ_API_KEY")
groq_client = Groq(api_key=groq_key) if groq_key else None

supabase_url = os.getenv("SUPABASE_URL")
supabase_key = os.getenv("SUPABASE_SECRET_KEY")

supabase = None

if supabase_url and supabase_key:
    supabase = create_client(supabase_url, supabase_key)
    print("Supabase connection ready")
else:
    print("WARNING: Supabase credentials missing")

# ---------------- INCIDENT THRESHOLDS ----------------

HARSH_BRAKING_LIMIT = -6.0
COLLISION_LIMIT = -10.0
SUDDEN_STEERING_LIMIT = 45.0
MIN_STEERING_SPEED = 40.0

HEADERS = [
    "Time", "Vehicle", "Speed",
    "Acceleration", "Steering", "Brake"
]

# ---------------- READ TELEMETRY ----------------

def read_telemetry():

    if not INPUT_FILE.exists():
        raise FileNotFoundError(
            f"Input file not found: {INPUT_FILE}. "
            "Run highway_simulator.py first."
        )

    cars = defaultdict(list)

    with INPUT_FILE.open(
        "r", newline="", encoding="utf-8-sig"
    ) as file:

        reader = csv.reader(file)

        for row in reader:

            if len(row) != 6:
                continue

            if row[0].strip().lower() == "time":
                continue

            try:
                time_value, car_id, speed, acceleration, steering, brake = row

                cars[car_id.strip()].append({
                    "time": time_value.strip(),
                    "speed": float(speed),
                    "acceleration": float(acceleration),
                    "steering": float(steering),
                    "brake": brake.strip().upper()
                })

            except (ValueError, TypeError):
                continue

    if not cars:
        raise ValueError("No valid vehicle telemetry found.")

    return cars

# ---------------- INCIDENT DETECTION ----------------

def detect_incidents(readings):

    results = []

    for current in readings:

        incident = ""

        # Priority 1: Collision
        if current["acceleration"] <= COLLISION_LIMIT:
            incident = "POSSIBLE_COLLISION"

        # Priority 2: Harsh braking
        elif (
            current["acceleration"] <= HARSH_BRAKING_LIMIT
            and current["brake"] == "ON"
        ):
            incident = "HARSH_BRAKING"

        # Priority 3: Sudden steering
        elif (
            abs(current["steering"]) >= SUDDEN_STEERING_LIMIT
            and current["speed"] >= MIN_STEERING_SPEED
        ):
            incident = "SUDDEN_STEERING"

        results.append({
            "reading": current,
            "incident": incident
        })

    return results

# ---------------- GROQ AI EXPLANATION ----------------

def ask_groq(car_id, results):

    incident_counts = defaultdict(int)

    for item in results:
        if item["incident"]:
            incident_counts[item["incident"]] += 1

    if incident_counts:
        detected = ", ".join(
            f"{name}: {count} reading(s)"
            for name, count in incident_counts.items()
        )
    else:
        detected = "NO INCIDENT DETECTED"

    if groq_client is None:

        if incident_counts:
            return (
                f"Detected {detected}. "
                "Telemetry crossed the incident threshold."
            )

        return "No incidents were detected. Vehicle is operating normally."

    prompt = f"""
You are an automotive telemetry analysis assistant.

Vehicle: {car_id}
Total readings: {len(results)}
Rule-based detection: {detected}

Explain only the detected incident types.
Do not invent incidents.
A possible collision is not a confirmed collision.
If no incident was detected, say the vehicle is operating normally.
Use simple language and only 1-2 short sentences.
"""

    try:

        response = groq_client.chat.completions.create(
            model="openai/gpt-oss-120b",
            messages=[
                {"role": "user", "content": prompt}
            ],
            temperature=0.2
        )

        return response.choices[0].message.content.strip()

    except Exception as error:
        return f"AI explanation unavailable: {error}"

# ---------------- CSV SAVE ----------------

def save_csv(path, header, rows):

    with path.open(
        "w", newline="", encoding="utf-8-sig"
    ) as file:

        writer = csv.writer(file)
        writer.writerow(header)
        writer.writerows(rows)

# ---------------- SUPABASE UPLOAD ----------------

def upload_to_supabase(rows):

    if supabase is None:
        print("Supabase upload skipped: connection unavailable.")
        return

    if not rows:
        print("No records to upload.")
        return

    try:

        batch_size = 500

        for start in range(0, len(rows), batch_size):

            batch = rows[start:start + batch_size]

            supabase.table("vehicle_telemetry").insert(
                batch
            ).execute()

            print(
                "Supabase uploaded:",
                len(batch),
                "records"
            )

        print("Supabase upload completed!")

    except Exception as error:
        print("Supabase upload error:", error)

# ---------------- MAIN ----------------

def main():

    cars = read_telemetry()

    normal_rows = []
    incident_rows = []
    analysis_rows = []

    for car_id, readings in sorted(cars.items()):

        results = detect_incidents(readings)

        ai_explanation = ask_groq(car_id, results)

        incident_count = 0

        for item in results:

            reading = item["reading"]
            incident = item["incident"]

            if incident:

                incident_count += 1

                incident_rows.append([
                    reading["time"],
                    car_id,
                    incident,
                    reading["speed"],
                    reading["acceleration"],
                    reading["steering"],
                    reading["brake"]
                ])

                status = incident

            else:

                normal_rows.append([
                    reading["time"],
                    car_id,
                    reading["speed"],
                    reading["acceleration"],
                    reading["steering"],
                    reading["brake"]
                ])

                status = "NO INCIDENT"

            analysis_rows.append([
                reading["time"],
                car_id,
                status,
                reading["speed"],
                reading["acceleration"],
                reading["steering"],
                reading["brake"],
                ai_explanation
            ])

        print("\n------------------------------")
        print("Vehicle:", car_id)
        print("Total readings:", len(readings))
        print("Incident readings:", incident_count)
        print("Normal readings:", len(readings) - incident_count)
        print("AI Analysis:", ai_explanation)

    # Save CSV files

    save_csv(NORMAL_FILE, HEADERS, normal_rows)

    save_csv(
        INCIDENT_FILE,
        [
            "Time", "Vehicle", "Incident_Type",
            "Speed", "Acceleration", "Steering", "Brake"
        ],
        incident_rows
    )

    save_csv(
        ANALYSIS_FILE,
        [
            "Time", "Vehicle", "Status", "Speed",
            "Acceleration", "Steering", "Brake", "AI_Analysis"
        ],
        analysis_rows
    )

    # Prepare Supabase records

    supabase_rows = []

    for row in analysis_rows:

        supabase_rows.append({
            "Time": row[0],
            "Vehicle": row[1],
            "Status": row[2],
            "Speed": row[3],
            "Acceleration": row[4],
            "Steering": row[5],
            "Brake": row[6],
            "AI_Analysis": row[7]
        })

    # Upload all analysed records

    upload_to_supabase(supabase_rows)

    print("\n================================")
    print("AI ANALYSIS COMPLETED")
    print("Cars analysed:", len(cars))
    print("Normal readings:", len(normal_rows))
    print("Incident readings:", len(incident_rows))
    print("Normal file:", NORMAL_FILE)
    print("Incident file:", INCIDENT_FILE)
    print("Analysis file:", ANALYSIS_FILE)
    print("================================")


if __name__ == "__main__":
    main()

