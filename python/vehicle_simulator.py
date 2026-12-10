
import tkinter as tk
import random
import time
import csv
from pathlib import Path

# Project directory
ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "sample_data"
DATA.mkdir(exist_ok=True)

CSV_FILE = DATA / "vehicle_data.csv"

# Main window
root = tk.Tk()
root.title("DriveTrace AI - Vehicle Simulator")
root.geometry("1150x720")
root.configure(bg="#17212b")

main = tk.Frame(root, bg="#17212b")
main.pack(fill="both", expand=True, padx=12, pady=12)

# LEFT SIDE - HIGHWAY
road_frame = tk.Frame(main, bg="#17212b")
road_frame.pack(side="left", fill="both", expand=True)

tk.Label(
    road_frame,
    text="DRIVETRACE AI - HIGHWAY SIMULATOR",
    font=("Arial", 15, "bold"),
    fg="white",
    bg="#17212b"
).pack(pady=8)

canvas = tk.Canvas(
    road_frame,
    width=760,
    height=620,
    bg="#444444",
    highlightthickness=0
)
canvas.pack()

# RIGHT SIDE - DASHBOARD
dashboard = tk.Frame(main, bg="#263746", width=330)
dashboard.pack(side="right", fill="y", padx=(12, 0))
dashboard.pack_propagate(False)

tk.Label(
    dashboard,
    text="VEHICLE DASHBOARD",
    font=("Arial", 17, "bold"),
    fg="white",
    bg="#263746"
).pack(pady=25)

vehicle_id_label = tk.Label(
    dashboard,
    text="Select a car",
    font=("Arial", 15, "bold"),
    fg="#00e5ff",
    bg="#263746"
)
vehicle_id_label.pack(pady=15)

value_labels = {}

for name in ["Speed", "Acceleration", "Steering", "Brake"]:

    frame = tk.Frame(dashboard, bg="#34495e")
    frame.pack(fill="x", padx=15, pady=10)

    tk.Label(
        frame,
        text=name,
        font=("Arial", 12),
        fg="white",
        bg="#34495e"
    ).pack(side="left", padx=10, pady=15)

    value_labels[name] = tk.Label(
        frame,
        text="--",
        font=("Arial", 13, "bold"),
        fg="#00e5ff",
        bg="#34495e"
    )
    value_labels[name].pack(side="right", padx=10)

tk.Label(
    dashboard,
    text="Click any vehicle to view its values",
    font=("Arial", 10),
    fg="white",
    bg="#263746",
    wraplength=280
).pack(side="bottom", pady=20)

# HIGHWAY DESIGN
canvas.create_rectangle(
    0, 0, 760, 620,
    fill="#444444",
    outline=""
)

canvas.create_line(
    15, 0, 15, 620,
    fill="white", width=5
)

canvas.create_line(
    745, 0, 745, 620,
    fill="white", width=5
)

# Four lanes
for x in [197, 383, 569]:
    for y in range(0, 620, 80):
        canvas.create_line(
            x, y, x, y + 40,
            fill="white", width=3
        )

# VEHICLES
cars = []

colors = [
    "#e74c3c", "#3498db",
    "#f1c40f", "#2ecc71",
    "#9b59b6", "#e67e22",
    "#ecf0f1", "#ff69b4"
]

selected_car = None

def create_car(x, y, color, car_id):

    parts = []

    # Main body
    parts.append(canvas.create_rectangle(
        x-27, y-42, x+27, y+42,
        fill=color,
        outline="white",
        width=2
    ))

    # Front bonnet
    parts.append(canvas.create_polygon(
        x-20, y-42,
        x+20, y-42,
        x+24, y-22,
        x-24, y-22,
        fill=color,
        outline="white"
    ))

    # Roof
    parts.append(canvas.create_polygon(
        x-20, y-17,
        x+20, y-17,
        x+17, y+20,
        x-17, y+20,
        fill="#263746",
        outline="white",
        width=2
    ))

    # Front windshield
    parts.append(canvas.create_polygon(
        x-18, y-18,
        x+18, y-18,
        x+15, y-5,
        x-15, y-5,
        fill="#85d6f5",
        outline="white"
    ))

    # Rear windshield
    parts.append(canvas.create_polygon(
        x-15, y+8,
        x+15, y+8,
        x+18, y+19,
        x-18, y+19,
        fill="#85d6f5",
        outline="white"
    ))

    # Four wheels
    for wx in [x-29, x+29]:
        for wy in [y-27, y+27]:
            parts.append(canvas.create_rectangle(
                wx-4, wy-9,
                wx+4, wy+9,
                fill="#111111",
                outline="black"
            ))

    # Headlights and tail lights
    for hx in [x-17, x+17]:

        parts.append(canvas.create_oval(
            hx-4, y-42,
            hx+4, y-36,
            fill="#fff176",
            outline=""
        ))

        parts.append(canvas.create_oval(
            hx-4, y+36,
            hx+4, y+42,
            fill="#ff3333",
            outline=""
        ))

    # Vehicle ID
    parts.append(canvas.create_text(
        x, y,
        text=car_id,
        fill="white",
        font=("Arial", 8, "bold")
    ))

    return parts


# Create 8 vehicles
for i in range(8):

    lane = i % 4

    x = 105 + lane * 185
    y = 70 + (i // 4) * 260

    car_id = f"CAR-{i+1:03}"

    parts = create_car(
        x, y, colors[i], car_id
    )

    cars.append({
        "id": car_id,
        "x": x,
        "y": y,
        "speed": random.randint(20, 70),
        "acceleration": 0.0,
        "steering": 0,
        "brake": "OFF",
        "parts": parts
    })


# SELECT VEHICLE
def select_car(event):

    global selected_car

    clicked = canvas.find_overlapping(
        event.x-5,
        event.y-5,
        event.x+5,
        event.y+5
    )

    selected_car = None

    for car in cars:

        if any(part in clicked for part in car["parts"]):
            selected_car = car
            break

    if selected_car:

        vehicle_id_label.config(
            text=selected_car["id"]
        )

        update_dashboard()


canvas.bind("<Button-1>", select_car)


# DASHBOARD VALUES ONLY
def update_dashboard():

    if selected_car is None:
        return

    value_labels["Speed"].config(
        text=f'{selected_car["speed"]} km/h'
    )

    value_labels["Acceleration"].config(
        text=f'{selected_car["acceleration"]:.2f} m/s²'
    )

    value_labels["Steering"].config(
        text=f'{selected_car["steering"]}°'
    )

    value_labels["Brake"].config(
        text=selected_car["brake"]
    )


# VEHICLE SIMULATION
def move_cars():

    for car in cars:

        old_speed = car["speed"]

        car["brake"] = random.choices(
            ["ON", "OFF"],
            weights=[1, 9]
        )[0]

        if car["brake"] == "ON":

            car["speed"] = max(
                0,
                car["speed"] - random.randint(1, 4)
            )

        else:

            car["speed"] = min(
                100,
                car["speed"] + random.randint(0, 3)
            )

        # Acceleration in m/s2
        car["acceleration"] = (
            (car["speed"] - old_speed) / 3.6
        )

        car["steering"] = random.randint(-10, 10)

        # Vehicle movement
        dy = max(1, car["speed"] / 15)

        for part in car["parts"]:
            canvas.move(part, 0, dy)

        car["y"] += dy

        # Reset vehicle after reaching bottom
        if car["y"] > 680:

            for part in car["parts"]:
                canvas.move(part, 0, -760)

            car["y"] -= 760

        # Save all vehicle values
        with open(CSV_FILE, "a", newline="") as file:

            writer = csv.writer(file)

            writer.writerow([
                time.strftime("%Y-%m-%d %H:%M:%S"),
                car["id"],
                car["speed"],
                round(car["acceleration"], 2),
                car["steering"],
                car["brake"]
            ])

    # Refresh selected vehicle dashboard
    if selected_car:
        update_dashboard()

    root.after(1000, move_cars)


# CSV FILE HEADER
if not CSV_FILE.exists() or CSV_FILE.stat().st_size == 0:

    with open(CSV_FILE, "w", newline="") as file:

        writer = csv.writer(file)

        writer.writerow([
            "Time",
            "Vehicle ID",
            "Speed",
            "Acceleration",
            "Steering",
            "Brake"
        ])


# START SIMULATOR
move_cars()
root.mainloop()
