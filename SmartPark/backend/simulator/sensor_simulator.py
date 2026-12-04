"""
SmartPark Python Sensor Simulator (Competition Demo Tool).

NOTE: This simulator models parking occupancy events for demonstration and load
testing. It is not a production IoT hardware network.
"""

import argparse
import json
import os
import random
import signal
import sys
import time
import uuid
from datetime import datetime, timezone

import requests


RUNNING = True


def _handle_signal(_signum, _frame):
    global RUNNING
    RUNNING = False


signal.signal(signal.SIGINT, _handle_signal)
signal.signal(signal.SIGTERM, _handle_signal)


def load_config(config_path: str) -> dict:
    with open(config_path, "r", encoding="utf-8") as fh:
        return json.load(fh)


def load_sensors(manifest_path: str, desired_count: int) -> list[dict]:
    if not os.path.exists(manifest_path):
        raise FileNotFoundError(
            f"Sensor manifest not found at {manifest_path}. Run 'python seed.py' first."
        )
    with open(manifest_path, "r", encoding="utf-8") as fh:
        base_sensors = json.load(fh)

    if not base_sensors:
        raise ValueError("Sensor manifest is empty.")

    # Support 10, 50, or 100 simulated sensors by repeating registered sensors across cycles
    # or slicing to exact count when <= len(base_sensors)
    if desired_count <= len(base_sensors):
        return base_sensors[:desired_count]

    expanded = []
    for i in range(desired_count):
        item = dict(base_sensors[i % len(base_sensors)])
        item["virtual_instance"] = i + 1
        expanded.append(item)
    return expanded


def run_simulator(
    api_url: str,
    sensors: list[dict],
    interval_seconds: float,
    max_cycles: int,
    timeout_seconds: int,
    global_secret: str = "",
):
    session = requests.Session()
    sent_count = 0
    success_count = 0
    failed_count = 0
    cycle = 0

    current_states = {s["slot_id"]: random.choice(["available", "occupied"]) for s in sensors}

    print("=" * 68)
    print("SmartPark Sensor Simulator Started (Demo Mode)")
    print(f"  Target API:       {api_url}")
    print(f"  Simulated Nodes:  {len(sensors)}")
    print(f"  Interval (sec):   {interval_seconds}")
    print(f"  Max Cycles:       {'infinite (Ctrl+C to stop)' if max_cycles <= 0 else max_cycles}")
    print("=" * 68)

    while RUNNING and (max_cycles <= 0 or cycle < max_cycles):
        cycle += 1
        batch_size = min(len(sensors), max(1, len(sensors) // 3))
        chosen = random.sample(sensors, k=batch_size)

        for sensor in chosen:
            if not RUNNING:
                break
            prev = current_states.get(sensor["slot_id"], "available")
            next_state = "occupied" if prev == "available" else "available"
            current_states[sensor["slot_id"]] = next_state

            event_id = f"SIM_{uuid.uuid4().hex[:12].upper()}"
            payload = {
                "sensor_id": sensor["sensor_id"],
                "event_id": event_id,
                "slot_id": sensor["slot_id"],
                "status": next_state,
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }
            headers = {
                "Content-Type": "application/json",
                "X-Sensor-Key": sensor.get("api_key", ""),
            }
            if global_secret:
                headers["X-Sensor-Secret"] = global_secret

            sent_count += 1
            try:
                resp = session.post(
                    api_url, json=payload, headers=headers, timeout=timeout_seconds
                )
                if 200 <= resp.status_code < 300:
                    success_count += 1
                    print(
                        f"[OK]  {sensor['sensor_id']} -> {sensor['slot_id']} = {next_state:<9} ({event_id})"
                    )
                else:
                    failed_count += 1
                    msg = ""
                    try:
                        msg = resp.json().get("message", resp.text[:80])
                    except Exception:
                        msg = resp.text[:80]
                    print(
                        f"[ERR] {sensor['sensor_id']} ({resp.status_code}): {msg}"
                    )
            except requests.RequestException as exc:
                failed_count += 1
                print(f"[NET] {sensor['sensor_id']} request failed: {type(exc).__name__}")

        print(
            f"--- Cycle {cycle} Summary | Sent: {sent_count} | Success: {success_count} | Failed: {failed_count} ---"
        )
        if RUNNING and (max_cycles <= 0 or cycle < max_cycles):
            time.sleep(interval_seconds)

    print("\nSimulator stopped.")
    print(f"Final Totals -> Sent: {sent_count}, Success: {success_count}, Failed: {failed_count}")
    return {"sent": sent_count, "success": success_count, "failed": failed_count}


def main():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    default_cfg_path = os.path.join(base_dir, "config.json")

    parser = argparse.ArgumentParser(description="SmartPark Occupancy Sensor Simulator")
    parser.add_argument("--config", default=default_cfg_path, help="Path to simulator JSON config")
    parser.add_argument("--sensors", type=int, help="Number of simulated sensors (e.g., 10, 50, 100)")
    parser.add_argument("--interval", type=float, help="Seconds between simulation cycles")
    parser.add_argument("--cycles", type=int, help="Maximum number of cycles (0 = continuous)")
    parser.add_argument("--url", help="Override target sensor ingestion URL")
    args = parser.parse_args()

    cfg = load_config(args.config)
    api_url = args.url or cfg.get("api_url", "http://localhost:5000/api/sensors/events")
    count = args.sensors or int(cfg.get("sensor_count", 10))
    interval = args.interval if args.interval is not None else float(cfg.get("interval_seconds", 3.0))
    cycles = args.cycles if args.cycles is not None else int(cfg.get("max_cycles", 0))
    timeout = int(cfg.get("timeout_seconds", 5))
    manifest = cfg.get("sensors_manifest_path", "sensors_manifest.json")
    if not os.path.isabs(manifest):
        manifest = os.path.join(base_dir, manifest)

    try:
        sensors = load_sensors(manifest, count)
    except Exception as exc:
        print(f"Failed to load sensor manifest: {exc}", file=sys.stderr)
        sys.exit(1)

    run_simulator(
        api_url=api_url,
        sensors=sensors,
        interval_seconds=interval,
        max_cycles=cycles,
        timeout_seconds=timeout,
        global_secret=cfg.get("fallback_global_secret", ""),
    )


if __name__ == "__main__":
    main()
