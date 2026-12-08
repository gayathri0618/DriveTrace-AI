import time
import random
import socket

HOST = "127.0.0.1"
PORT = 9000

# Connect to QNX receiver
client = socket.create_connection((HOST, PORT))

print("Connected to QNX receiver!")

speed = 0

try:
    while True:

        # Store previous speed
        old_speed = speed

        # Generate brake status
        brake = random.choice(["ON", "OFF"])

        # Change vehicle speed
        if brake == "ON":
            speed -= 5
        else:
            speed += random.randint(1, 5)

        # Minimum and maximum speed
        speed = max(0, min(speed, 100))

        # Calculate acceleration
        acceleration = round((speed - old_speed) / 3.6, 2)

        # Generate steering angle
        steering = random.randint(-30, 30)

        # Display vehicle data
        print("Speed:", speed, "km/h")
        print("Acceleration:", acceleration, "m/s2")
        print("Steering:", steering, "degrees")
        print("Brake:", brake)
        print("------------------------")

        # Prepare sensor data in CSV format
        data = f"{speed},{acceleration},{steering},{brake}\n"

        # Send sensor data to QNX
        client.sendall(data.encode("utf-8"))

        time.sleep(1)

except KeyboardInterrupt:
    print("\nSimulator stopped.")

finally:
    client.close()