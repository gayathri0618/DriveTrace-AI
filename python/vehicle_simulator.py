import time
import socket

HOST = "127.0.0.1"
PORT = 9000

SAMPLE_RATE = 10
INTERVAL = 1.0 / SAMPLE_RATE

speed = 0.0

client = socket.create_connection((HOST, PORT))

print("DriveTrace AI - Vehicle Simulator")
print("Connected to QNX")
print("Sampling rate: 10 Hz")

start_time = time.monotonic()
previous_time = start_time
next_sample = start_time + INTERVAL

try:
    while True:

        time.sleep(max(0, next_sample - time.monotonic()))

        current_time = time.monotonic()
        elapsed = current_time - start_time
        dt = current_time - previous_time
        previous_time = current_time

        old_speed = speed

        # Default normal driving
        brake = "OFF"
        steering = 5
        impact = 0
        acceleration = 1.4
        scenario = "NORMAL DRIVING"

        # Harsh braking incident
        if 12 <= elapsed < 13:

            brake = "ON"
            acceleration = -8.0
            scenario = "HARSH BRAKING"

        # Collision incident
        elif 24 <= elapsed < 25:

            brake = "ON"
            acceleration = -12.0
            impact = 1
            scenario = "COLLISION"

        # Sudden steering incident
        elif 36 <= elapsed < 37:

            steering = 50
            acceleration = 0.0
            scenario = "SUDDEN STEERING"

        # Update vehicle speed
        speed += acceleration * dt * 3.6
        speed = max(0.0, min(speed, 100.0))

        # Calculate actual simulated acceleration
        acceleration = (speed - old_speed) / (3.6 * dt)

        # Prepare sensor message
        data = (
            f"{speed:.2f},{acceleration:.2f},"
            f"{steering},{brake},{impact}\n"
        )

        # Send values to QNX
        client.sendall(data.encode("utf-8"))

        print(
            f"[{elapsed:.1f}s] {scenario} | "
            f"Speed: {speed:.2f} km/h | "
            f"Acceleration: {acceleration:.2f} | "
            f"Steering: {steering} | "
            f"Brake: {brake} | Impact: {impact}"
        )

        next_sample += INTERVAL

        if next_sample <= time.monotonic():
            next_sample = time.monotonic() + INTERVAL

except KeyboardInterrupt:
    print("\nSimulator stopped.")

finally:
    client.close()