"""DriveTrace AI - Multi-Vehicle Highway Simulator."""

import tkinter as tk
import random
import time
import socket
import threading
import queue
import csv
from pathlib import Path
from datetime import datetime


# ==========================================
# CONFIGURATION
# ==========================================

SAMPLE_RATE = 10
UPDATE_INTERVAL = 100

QNX_HOST = "127.0.0.1"
QNX_PORT = 9000

VEHICLE_COUNT = 8

ROAD_WIDTH = 760
ROAD_HEIGHT = 620
LANE_COUNT = 4
LANE_WIDTH = ROAD_WIDTH / LANE_COUNT

CAR_WIDTH = 54
CAR_HEIGHT = 88

BACKGROUND = "#16212b"
PANEL_COLOR = "#233645"
CARD_COLOR = "#30485b"
TEXT_COLOR = "#ffffff"
ACCENT_COLOR = "#22d3ee"

CAR_COLORS = [
    "#e74c3c",
    "#3498db",
    "#f1c40f",
    "#2ecc71",
    "#9b59b6",
    "#e67e22",
    "#bdc3c7",
    "#e84393"
]


# ==========================================
# TCP CLIENT
# ==========================================

class QNXConnection:

    def __init__(self):

        self.stop = threading.Event()

        self.pending = queue.Queue(maxsize=10)

        self.connected = False

        self.sent = 0
        self.dropped = 0

        self.worker = threading.Thread(
            target=self.run,
            daemon=True
        )

        self.worker.start()

    def submit(self, rows):

        if not self.connected:

            self.dropped += len(rows)
            return

        try:

            self.pending.put_nowait(rows)

        except queue.Full:

            self.dropped += len(rows)

    def run(self):

        while not self.stop.is_set():

            try:

                with socket.create_connection(
                    (QNX_HOST, QNX_PORT),
                    timeout=1
                ) as sock:

                    sock.setsockopt(
                        socket.IPPROTO_TCP,
                        socket.TCP_NODELAY,
                        1
                    )

                    self.connected = True

                    print("[QNX CONNECTED]")

                    while not self.stop.is_set():

                        try:

                            rows = self.pending.get(
                                timeout=0.1
                            )

                        except queue.Empty:

                            continue

                        try:

                            sock.sendall(
                                "".join(rows).encode("ascii")
                            )

                            self.sent += len(rows)

                        except OSError:

                            self.dropped += len(rows)

                            raise

            except OSError:

                pass

            finally:

                self.connected = False

                while True:

                    try:

                        self.dropped += len(
                            self.pending.get_nowait()
                        )

                    except queue.Empty:

                        break

            self.stop.wait(1)

    def close(self):

        self.stop.set()

        self.worker.join(timeout=2.5)


# ==========================================
# INDIVIDUAL VEHICLE
# ==========================================

class Vehicle:

    def __init__(self, number, lane, position, color):

        self.vehicle_id = f"CAR-{number:03d}"

        self.lane = lane
        self.y = position
        self.color = color

        self.speed = random.uniform(45, 80)

        self.target_speed = random.uniform(55, 90)

        self.acceleration = 0.0
        self.steering = 0.0

        self.brake = "OFF"
        self.impact = 0

        self.scenario = "NORMAL"
        self.scenario_end = 0.0

        # One-time automatic test scenarios, based on vehicle number.
        # The AI still detects incidents from telemetry values, not car IDs.
        scenario_plan = {
            2: ("SUDDEN_STEERING", 8.0),
            4: ("HARSH_BRAKING", 14.0),
            7: ("COLLISION", 23.0),
            8: ("SUDDEN_STEERING", 29.0),
        }
        planned = scenario_plan.get(number)
        self.planned_incident = planned[0] if planned else None
        self.planned_start = time.monotonic() + planned[1] if planned else None
        self.planned_started = False

        self.last_incident = float("-inf")

        self.next_control_update = 0.0
        self.normal_steering = 0.0

    def trigger_incident(self, incident_type):

        now = time.monotonic()

        # Allow previous event capture to finish

        if now - self.last_incident < 12:

            return False

        if (
            incident_type != "SUDDEN_STEERING"
            and self.speed < 5
        ):

            return False

        self.last_incident = now

        self.scenario = incident_type

        if incident_type == "COLLISION":

            self.scenario_end = now + 1.5

        else:

            self.scenario_end = now + 1.0

        return True

    def update(self, dt, current_time):

        old_speed = self.speed

        self.impact = 0
        self.brake = "OFF"

        # Finish current incident

        if (
            self.scenario != "NORMAL"
            and current_time >= self.scenario_end
        ):

            self.scenario = "NORMAL"

        # Automatically generate the assigned test event once.
        if (
            self.planned_incident is not None
            and not self.planned_started
            and current_time >= self.planned_start
        ):
            self.scenario = self.planned_incident
            self.scenario_started = current_time
            self.scenario_end = current_time + (
                1.5 if self.planned_incident == "COLLISION" else 1.0
            )
            self.planned_started = True
            print(
                f"[AUTO SCENARIO] {self.vehicle_id} - "
                f"{self.planned_incident}"
            )

        # Update normal driving controls

        if current_time >= self.next_control_update:

            self.target_speed = random.uniform(55, 90)

            self.normal_steering = random.randint(-10, 10)

            self.next_control_update = current_time + 1.0

        self.steering = self.normal_steering

        # Harsh braking

        if self.scenario == "HARSH_BRAKING":

            commanded_acceleration = -8.0

            self.brake = "ON"

        # Collision simulation

        elif self.scenario == "COLLISION":

            commanded_acceleration = -12.0

            self.brake = "ON"

            self.impact = 1

        # Sudden steering

        elif self.scenario == "SUDDEN_STEERING":

            commanded_acceleration = 0.0

            self.steering = 65

        # Normal driving

        else:

            speed_difference = (
                self.target_speed - self.speed
            )

            commanded_acceleration = max(
                -1.5,
                min(1.5, speed_difference / 10.0)
            )

            if commanded_acceleration < -0.5:

                self.brake = "ON"

        # Update vehicle speed

        self.speed += commanded_acceleration * dt * 3.6

        self.speed = max(
            0.0,
            min(self.speed, 100.0)
        )

        # Calculate actual acceleration

        self.acceleration = (
            (self.speed - old_speed) / (3.6 * dt)
        )

        # Move vehicle

        visual_speed = self.speed * 2.0

        self.y -= visual_speed * dt

        # Return to bottom of highway

        if self.y < -CAR_HEIGHT:

            self.y = ROAD_HEIGHT + CAR_HEIGHT

    def get_sensor_data(self):

        # Five-field TCP telemetry format

        return (
            f"{self.vehicle_id},"
            f"{self.speed:.2f},"
            f"{self.acceleration:.2f},"
            f"{self.steering:.2f},"
            f"{self.brake}\n"
        )


# ==========================================
# HIGHWAY SIMULATOR
# ==========================================

class HighwaySimulator:

    def __init__(self, root):

        self.root = root

        self.root.title(
            "DriveTrace AI - Vehicle Simulator"
        )

        self.root.geometry("1200x740")

        self.root.configure(bg=BACKGROUND)

        self.root.resizable(False, False)

        self.vehicles = []

        self.selected_vehicle = None

        self.create_vehicles()

        self.create_interface()

        self.selected_vehicle = self.vehicles[0]

        # Start TCP client

        self.qnx = QNXConnection()

        # Save new simulator telemetry separately; preserve existing CSV data
        self.project_root = Path(__file__).resolve().parents[1]
        self.data_dir = self.project_root / "sample_data"
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.csv_file = self.data_dir / "vehicle_data_scenarios.csv"

        # Start a fresh scenario-test CSV on every simulator launch.
        # Older vehicle_data_new.csv data remains untouched.
        with self.csv_file.open("w", newline="", encoding="utf-8") as file:
            writer = csv.writer(file)
            writer.writerow([
                "Time", "Vehicle", "Speed",
                "Acceleration", "Steering", "Brake"
            ])

        # Simulation timing

        self.previous_time = time.monotonic()

        self.next_sample = self.previous_time

        self.root.protocol(
            "WM_DELETE_WINDOW",
            self.close_application
        )

        self.update_simulation()

    # ======================================
    # CREATE EIGHT VEHICLES
    # ======================================

    def create_vehicles(self):

        for index in range(VEHICLE_COUNT):

            lane = index % LANE_COUNT

            position = (
                100
                + (index // LANE_COUNT) * 320
                + random.randint(0, 80)
            )

            vehicle = Vehicle(
                number=index + 1,
                lane=lane,
                position=position,
                color=CAR_COLORS[index]
            )

            self.vehicles.append(vehicle)

    # ======================================
    # CREATE GUI
    # ======================================

    def create_interface(self):

        title = tk.Label(
            self.root,
            text="DRIVETRACE AI - HIGHWAY SIMULATOR",
            font=("Arial", 20, "bold"),
            bg=BACKGROUND,
            fg=TEXT_COLOR
        )

        title.pack(pady=12)

        main_frame = tk.Frame(
            self.root,
            bg=BACKGROUND
        )

        main_frame.pack(
            fill="both",
            expand=True,
            padx=20,
            pady=5
        )

        # Highway canvas

        self.canvas = tk.Canvas(
            main_frame,
            width=ROAD_WIDTH,
            height=ROAD_HEIGHT,
            bg="#404040",
            highlightthickness=0
        )

        self.canvas.pack(
            side="left",
            padx=(0, 20)
        )

        self.canvas.bind(
            "<Button-1>",
            self.select_vehicle
        )

        # Dashboard

        dashboard = tk.Frame(
            main_frame,
            width=340,
            height=ROAD_HEIGHT,
            bg=PANEL_COLOR
        )

        dashboard.pack(
            side="right",
            fill="both",
            expand=True
        )

        dashboard.pack_propagate(False)

        tk.Label(
            dashboard,
            text="VEHICLE DASHBOARD",
            font=("Arial", 17, "bold"),
            bg=PANEL_COLOR,
            fg=TEXT_COLOR
        ).pack(pady=15)

        self.vehicle_label = tk.Label(
            dashboard,
            text="CAR-001",
            font=("Arial", 19, "bold"),
            bg=PANEL_COLOR,
            fg=ACCENT_COLOR
        )

        self.vehicle_label.pack(pady=8)

        # Sensor value cards

        self.speed_label = self.create_sensor_card(
            dashboard,
            "Speed"
        )

        self.acceleration_label = self.create_sensor_card(
            dashboard,
            "Acceleration"
        )

        self.steering_label = self.create_sensor_card(
            dashboard,
            "Steering"
        )

        self.brake_label = self.create_sensor_card(
            dashboard,
            "Brake"
        )

        self.impact_label = self.create_sensor_card(
            dashboard,
            "Impact"
        )

        # Current scenario

        self.scenario_label = tk.Label(
            dashboard,
            text="NORMAL",
            font=("Arial", 13, "bold"),
            fg="#4ade80",
            bg=PANEL_COLOR
        )

        self.scenario_label.pack(pady=12)

        tk.Label(
            dashboard,
            text="SIMULATE INCIDENT",
            font=("Arial", 12, "bold"),
            bg=PANEL_COLOR,
            fg=TEXT_COLOR
        ).pack(pady=5)

        # Incident buttons

        self.create_incident_button(
            dashboard,
            "Harsh Braking",
            "HARSH_BRAKING",
            "#b45309"
        )

        self.create_incident_button(
            dashboard,
            "Collision Impact",
            "COLLISION",
            "#b91c1c"
        )

        self.create_incident_button(
            dashboard,
            "Sudden Steering",
            "SUDDEN_STEERING",
            "#2563eb"
        )

        # TCP connection status

        self.status_label = tk.Label(
            dashboard,
            text="Connecting to QNX...",
            font=("Arial", 10),
            bg=PANEL_COLOR,
            fg="#a7f3d0",
            wraplength=320
        )

        self.status_label.pack(pady=12)

        tk.Label(
            dashboard,
            text="Click any vehicle to view its values",
            font=("Arial", 10),
            bg=PANEL_COLOR,
            fg="#cbd5e1"
        ).pack(pady=5)

    # ======================================
    # SENSOR CARD
    # ======================================

    def create_sensor_card(self, parent, name):

        frame = tk.Frame(
            parent,
            bg=CARD_COLOR,
            height=42
        )

        frame.pack(
            fill="x",
            padx=15,
            pady=4
        )

        frame.pack_propagate(False)

        tk.Label(
            frame,
            text=name,
            font=("Arial", 12),
            bg=CARD_COLOR,
            fg=TEXT_COLOR
        ).pack(
            side="left",
            padx=10
        )

        value = tk.Label(
            frame,
            text="--",
            font=("Arial", 12, "bold"),
            bg=CARD_COLOR,
            fg=ACCENT_COLOR
        )

        value.pack(
            side="right",
            padx=10
        )

        return value

    # ======================================
    # INCIDENT BUTTON
    # ======================================

    def create_incident_button(
        self,
        parent,
        text,
        incident_type,
        color
    ):

        button = tk.Button(
            parent,
            text=text,
            font=("Arial", 11, "bold"),
            bg=color,
            fg=TEXT_COLOR,
            activebackground=color,
            activeforeground=TEXT_COLOR,
            relief="flat",
            cursor="hand2",
            command=lambda: self.trigger_incident(
                incident_type
            )
        )

        button.pack(
            fill="x",
            padx=25,
            pady=3
        )

    # ======================================
    # DRAW HIGHWAY
    # ======================================

    def draw_road(self):

        self.canvas.delete("all")

        # Road boundaries

        self.canvas.create_line(
            5, 0,
            5, ROAD_HEIGHT,
            fill="white",
            width=4
        )

        self.canvas.create_line(
            ROAD_WIDTH - 5, 0,
            ROAD_WIDTH - 5, ROAD_HEIGHT,
            fill="white",
            width=4
        )

        # Lane markings

        for lane in range(1, LANE_COUNT):

            x = lane * LANE_WIDTH

            self.canvas.create_line(
                x, 0,
                x, ROAD_HEIGHT,
                fill="white",
                width=2,
                dash=(35, 35)
            )

    # ======================================
    # DRAW VEHICLE
    # ======================================

    def draw_vehicle(self, vehicle):

        x = (
            vehicle.lane * LANE_WIDTH
            + LANE_WIDTH / 2
        )

        y = vehicle.y

        left = x - CAR_WIDTH / 2

        right = x + CAR_WIDTH / 2

        top = y

        bottom = y + CAR_HEIGHT

        tag = vehicle.vehicle_id

        selected = (
            vehicle == self.selected_vehicle
        )

        # Selected vehicle outline

        if selected:

            self.canvas.create_rectangle(
                left - 8,
                top - 8,
                right + 8,
                bottom + 8,
                outline=ACCENT_COLOR,
                width=3,
                tags=(tag,)
            )

        # Incident outline

        if vehicle.scenario != "NORMAL":

            self.canvas.create_rectangle(
                left - 12,
                top - 12,
                right + 12,
                bottom + 12,
                outline="#ff4444",
                width=3,
                tags=(tag,)
            )

        # Four tyres

        for wheel_y in (top + 12, bottom - 25):

            self.canvas.create_rectangle(
                left - 6,
                wheel_y,
                left + 4,
                wheel_y + 18,
                fill="#111111",
                outline="",
                tags=(tag,)
            )

            self.canvas.create_rectangle(
                right - 4,
                wheel_y,
                right + 6,
                wheel_y + 18,
                fill="#111111",
                outline="",
                tags=(tag,)
            )

        # Vehicle body

        self.canvas.create_rectangle(
            left,
            top,
            right,
            bottom,
            fill=vehicle.color,
            outline="#eeeeee",
            width=2,
            tags=(tag,)
        )

        # Front windshield

        self.canvas.create_polygon(
            left + 8, top + 14,
            right - 8, top + 14,
            right - 5, top + 32,
            left + 5, top + 32,
            fill="#a5d8ef",
            outline="white",
            tags=(tag,)
        )

        # Rear windshield

        self.canvas.create_rectangle(
            left + 7,
            bottom - 27,
            right - 7,
            bottom - 12,
            fill="#87bdd5",
            outline="white",
            tags=(tag,)
        )

        # Headlights

        for light_x in (
            left + 4,
            right - 12
        ):

            self.canvas.create_rectangle(
                light_x,
                top + 3,
                light_x + 8,
                top + 8,
                fill="#fff4a3",
                outline="",
                tags=(tag,)
            )

        # Brake lights

        brake_color = (
            "#ff0000"
            if vehicle.brake == "ON"
            else "#8b2222"
        )

        for light_x in (
            left + 4,
            right - 12
        ):

            self.canvas.create_rectangle(
                light_x,
                bottom - 8,
                light_x + 8,
                bottom - 3,
                fill=brake_color,
                outline="",
                tags=(tag,)
            )

        # Vehicle ID

        self.canvas.create_text(
            x,
            top + 44,
            text=vehicle.vehicle_id,
            font=("Arial", 8, "bold"),
            fill="white",
            tags=(tag,)
        )

    # ======================================
    # CLICKABLE VEHICLE SELECTION
    # ======================================

    def select_vehicle(self, event):

        items = self.canvas.find_overlapping(
            event.x,
            event.y,
            event.x,
            event.y
        )

        for item in reversed(items):

            tags = self.canvas.gettags(item)

            for vehicle in self.vehicles:

                if vehicle.vehicle_id in tags:

                    self.selected_vehicle = vehicle

                    self.update_dashboard()

                    return

    # ======================================
    # TRIGGER INCIDENT
    # ======================================

    def trigger_incident(self, incident_type):

        if self.selected_vehicle is None:

            return

        if not self.selected_vehicle.trigger_incident(
            incident_type
        ):

            print(
                "Incident cooldown or vehicle speed "
                "too low; try again shortly."
            )

            return

        print(
            f"[INCIDENT SIMULATION] "
            f"{self.selected_vehicle.vehicle_id} "
            f"- {incident_type}"
        )

    # ======================================
    # UPDATE VEHICLE DASHBOARD
    # ======================================

    def update_dashboard(self):

        vehicle = self.selected_vehicle

        if vehicle is None:

            return

        self.vehicle_label.config(
            text=vehicle.vehicle_id
        )

        self.speed_label.config(
            text=f"{vehicle.speed:.2f} km/h"
        )

        self.acceleration_label.config(
            text=f"{vehicle.acceleration:.2f} m/s²"
        )

        self.steering_label.config(
            text=f"{vehicle.steering:.0f}°"
        )

        self.brake_label.config(
            text=vehicle.brake,
            fg=(
                "#ff5555"
                if vehicle.brake == "ON"
                else ACCENT_COLOR
            )
        )

        self.impact_label.config(
            text=(
                "DETECTED"
                if vehicle.impact == 1
                else "NONE"
            ),
            fg=(
                "#ff5555"
                if vehicle.impact == 1
                else ACCENT_COLOR
            )
        )

        self.scenario_label.config(
            text=vehicle.scenario.replace("_", " "),
            fg=(
                "#4ade80"
                if vehicle.scenario == "NORMAL"
                else "#ff5555"
            )
        )

    # ======================================
    # MAIN SIMULATION LOOP
    # ======================================

    def save_telemetry(self):
        timestamp = datetime.now().strftime("%H:%M:%S")

        with self.csv_file.open("a", newline="", encoding="utf-8") as file:
            writer = csv.writer(file)

            for vehicle in self.vehicles:
                writer.writerow([
                    timestamp,
                    vehicle.vehicle_id,
                    f"{vehicle.speed:.2f}",
                    f"{vehicle.acceleration:.2f}",
                    f"{vehicle.steering:.2f}",
                    vehicle.brake
                ])

    def update_simulation(self):

        current_time = time.monotonic()

        dt = max(
            current_time - self.previous_time,
            0.001
        )

        self.previous_time = current_time

        self.draw_road()

        sensor_messages = []

        # Generate telemetry for ALL eight cars

        for vehicle in self.vehicles:

            vehicle.update(
                dt,
                current_time
            )

            self.draw_vehicle(vehicle)

            sensor_messages.append(
                vehicle.get_sensor_data()
            )

        self.latest_sensor_data = sensor_messages

        # Save all eight cars' readings locally for AI analysis
        self.save_telemetry()

        # Send all vehicle readings to QNX

        self.qnx.submit(sensor_messages)

        # Display connection status

        status = (
            "QNX Connected"
            if self.qnx.connected
            else "QNX Offline - Reconnecting"
        )

        self.status_label.config(
            text=(
                f"{status}\n"
                f"Sent: {self.qnx.sent} | "
                f"Dropped: {self.qnx.dropped}"
            ),
            fg=(
                "#4ade80"
                if self.qnx.connected
                else "#ff5555"
            ),
            wraplength=320
        )

        # Display selected vehicle values

        self.update_dashboard()

        # Maintain approximately 10 Hz

        self.next_sample += 1 / SAMPLE_RATE

        now = time.monotonic()

        if self.next_sample <= now:

            self.next_sample = now + 1 / SAMPLE_RATE

        delay = max(
            1,
            int((self.next_sample - now) * 1000)
        )

        self.root.after(
            delay,
            self.update_simulation
        )

    # ======================================
    # CLOSE APPLICATION
    # ======================================

    def close_application(self):

        self.qnx.close()

        self.root.destroy()


# ==========================================
# START APPLICATION
# ==========================================

if __name__ == "__main__":

    root = tk.Tk()

    app = HighwaySimulator(root)

    root.mainloop()