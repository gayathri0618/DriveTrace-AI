"""
DriveTrace AI - Automatic QNX Event Synchronization

Automatically transfers completed event recordings
from QNX to Windows and verifies SHA-256 checksums.
"""

import hashlib
import os
import re
import subprocess
import tempfile
import time

from pathlib import Path


# ==========================================
# CONFIGURATION
# ==========================================

QNX_HOST = "127.0.0.1"

QNX_PORT = 2222

QNX_USER = "root"

SSH_MAC = "hmac-sha2-512"

SSH_KEY = (
    Path.home()
    / ".ssh"
    / "drivetrace_qnx"
)

REMOTE_EVENT_DIR = "/data/drivetrace/events"

PROJECT_ROOT = Path(__file__).resolve().parents[1]

LOCAL_EVENT_DIR = PROJECT_ROOT / "sample_data"

SYNC_INTERVAL = 5

REMOTE = f"{QNX_USER}@{QNX_HOST}"


# ==========================================
# SSH CONFIGURATION
# ==========================================

SSH_OPTIONS = [
    "-i", str(SSH_KEY),
    "-o", "BatchMode=yes",
    "-o", "IdentitiesOnly=yes",
    "-o", f"MACs={SSH_MAC}",
    "-o", "StrictHostKeyChecking=yes",
    "-o", "ConnectTimeout=5"
]


# ==========================================
# EXECUTE COMMAND
# ==========================================

def run_command(command):

    result = subprocess.run(
        command,
        capture_output=True,
        text=True,
        timeout=30
    )

    if result.returncode != 0:

        raise RuntimeError(
            result.stderr.strip()
            or "Command execution failed"
        )

    return result.stdout.strip()


# ==========================================
# LIST REMOTE EVENT FILES
# ==========================================

def get_remote_files():

    command = [
        "ssh",
        *SSH_OPTIONS,
        "-p", str(QNX_PORT),
        REMOTE,
        f"ls -1 {REMOTE_EVENT_DIR}"
    ]

    output = run_command(command)

    return set(output.splitlines())


# ==========================================
# IDENTIFY COMPLETED EVENT FILES
# ==========================================

def get_completed_events(remote_files):

    completed_events = []

    for filename in sorted(remote_files):

        # Accept only multi-vehicle CSV files

        if not re.fullmatch(
            r"CAR-\d{3}_[A-Za-z0-9_]+\.csv",
            filename
        ):

            continue

        # Require corresponding SHA-256 file

        checksum_name = filename + ".sha256"

        if checksum_name not in remote_files:

            continue

        completed_events.append(filename)

    return completed_events


# ==========================================
# DOWNLOAD FILE FROM QNX
# ==========================================

def download_file(filename, destination):

    remote_path = (
        f"{REMOTE}:{REMOTE_EVENT_DIR}/{filename}"
    )

    command = [
        "scp",
        *SSH_OPTIONS,
        "-P", str(QNX_PORT),
        remote_path,
        str(destination)
    ]

    run_command(command)


# ==========================================
# CALCULATE SHA-256
# ==========================================

def calculate_sha256(file_path):

    sha256 = hashlib.sha256()

    with open(file_path, "rb") as file:

        while True:

            chunk = file.read(65536)

            if not chunk:

                break

            sha256.update(chunk)

    return sha256.hexdigest()


# ==========================================
# VERIFY FILE INTEGRITY
# ==========================================

def verify_checksum(csv_path, checksum_path):

    if not csv_path.is_file():

        return False

    if not checksum_path.is_file():

        return False

    expected = checksum_path.read_text(
        encoding="ascii"
    ).strip().lower()

    if not re.fullmatch(
        r"[0-9a-f]{64}",
        expected
    ):

        return False

    actual = calculate_sha256(csv_path)

    return actual == expected


# ==========================================
# SYNCHRONIZE INDIVIDUAL EVENT
# ==========================================

def sync_event(filename):

    checksum_name = filename + ".sha256"

    local_csv = LOCAL_EVENT_DIR / filename

    local_checksum = LOCAL_EVENT_DIR / checksum_name

    # Skip previously downloaded verified events

    try:

        if verify_checksum(
            local_csv,
            local_checksum
        ):

            return False

    except (OSError, UnicodeError):

        pass

    print(f"\n[NEW EVENT] {filename}")

    # Download into a temporary directory first

    with tempfile.TemporaryDirectory(
        prefix=".sync_",
        dir=LOCAL_EVENT_DIR
    ) as temporary_dir:

        temp_path = Path(temporary_dir)

        temp_csv = temp_path / filename

        temp_checksum = temp_path / checksum_name

        # Download event CSV

        download_file(
            filename,
            temp_csv
        )

        print("[DOWNLOADED] Event CSV")

        # Download saved SHA-256

        download_file(
            checksum_name,
            temp_checksum
        )

        print("[DOWNLOADED] SHA-256")

        # Verify integrity before publishing

        if not verify_checksum(
            temp_csv,
            temp_checksum
        ):

            print("[FAILED] SHA-256 mismatch")

            return False

        print("[VERIFIED] SHA-256 PASS")

        # Publish checksum first

        os.replace(
            temp_checksum,
            local_checksum
        )

        # Publish verified CSV last

        os.replace(
            temp_csv,
            local_csv
        )

        print("[SYNC COMPLETE]")

        print(f"Saved to: {local_csv}")

        return True


# ==========================================
# CHECK AND SYNCHRONIZE EVENTS
# ==========================================

def synchronize_events():

    remote_files = get_remote_files()

    events = get_completed_events(remote_files)

    downloaded = 0

    for filename in events:

        try:

            if sync_event(filename):

                downloaded += 1

        except (
            OSError,
            ValueError,
            RuntimeError,
            subprocess.TimeoutExpired
        ) as error:

            print(
                f"[EVENT ERROR] {filename}: {error}"
            )

    return downloaded


# ==========================================
# MAIN SYNCHRONIZATION SERVICE
# ==========================================

def main():

    if not SSH_KEY.is_file():

        print("[ERROR] SSH private key not found")

        print(SSH_KEY)

        return

    LOCAL_EVENT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    print("=" * 55)

    print("DriveTrace AI - Automatic Event Synchronization")

    print("=" * 55)

    print(f"QNX Host       : {QNX_HOST}")

    print(f"SSH Port       : {QNX_PORT}")

    print(f"Remote Folder  : {REMOTE_EVENT_DIR}")

    print(f"Local Folder   : {LOCAL_EVENT_DIR}")

    print(f"Sync Interval  : {SYNC_INTERVAL} seconds")

    print("SHA-256        : ENABLED")

    print("Duplicate Check: ENABLED")

    print("=" * 55)

    print("Monitoring QNX for new incidents...")

    connected = False

    try:

        while True:

            try:

                downloaded = synchronize_events()

                if not connected:

                    print("[QNX CONNECTION SUCCESSFUL]")

                    connected = True

                if downloaded:

                    print(
                        f"[SUMMARY] "
                        f"{downloaded} new event(s) synced"
                    )

            except (
                RuntimeError,
                OSError,
                subprocess.TimeoutExpired
            ) as error:

                connected = False

                print(f"[CONNECTION ERROR] {error}")

                print("[RETRYING]")

            time.sleep(SYNC_INTERVAL)

    except KeyboardInterrupt:

        print("\nSynchronization stopped.")


# ==========================================
# START PROGRAM
# ==========================================

if __name__ == "__main__":

    main()