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
