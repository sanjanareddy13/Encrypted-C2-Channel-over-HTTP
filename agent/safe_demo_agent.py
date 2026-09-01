"""
Safe C2 Communication Demonstration Agent.

This program is for authorized cybersecurity lab/testing only.
It demonstrates periodic encrypted HTTP check-ins and jitter.
It does not execute commands received from the server.
"""

import json
import platform
import random
import socket
import time
import uuid
from pathlib import Path
from urllib import request as urllib_request
from urllib.error import URLError

from common.crypto import encrypt


SERVER_URL = "http://127.0.0.1:8080"
BEACON_INTERVAL = 10

AGENT_ID_FILE = Path(__file__).resolve().parent / ".demo_agent_id"


def get_agent_id():
    """Create and persist a demo agent identifier."""
    if AGENT_ID_FILE.exists():
        return AGENT_ID_FILE.read_text(encoding="utf-8").strip()

    agent_id = str(uuid.uuid4())
    AGENT_ID_FILE.write_text(agent_id, encoding="utf-8")
    return agent_id


def jittered_sleep(base_interval):
    """Sleep using a random interval between 80% and 120%."""
    jitter = random.uniform(0.8, 1.2)
    time.sleep(base_interval * jitter)


def beacon(checkin_url, agent_id):
    """Send an encrypted demo check-in to the server."""

    payload = {
        "agent_id": agent_id,
        "hostname": socket.gethostname(),
        "platform": platform.platform(),
        "demo": True,
    }

    payload_json = json.dumps(payload)
    encrypted_payload = encrypt(payload_json)

    request_body = {
        "data": encrypted_payload
    }

    req = urllib_request.Request(
        checkin_url,
        data=json.dumps(request_body).encode(),
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    with urllib_request.urlopen(req, timeout=10) as response:
        return json.loads(response.read().decode())


def main():
    agent_id = get_agent_id()
    checkin_url = SERVER_URL.rstrip("/") + "/api/checkin"

    print("=" * 50)
    print(" Safe Encrypted HTTP Demo Agent")
    print("=" * 50)
    print(f"Agent ID: {agent_id}")
    print(f"Server:   {checkin_url}")
    print(f"Interval: {BEACON_INTERVAL}s")
    print("-" * 50)

    while True:
        try:
            response = beacon(checkin_url, agent_id)
            print(f"[+] Check-in successful: {response}")

        except (URLError, OSError) as exc:
            print(f"[!] Connection failed: {exc}")

        except Exception as exc:
            print(f"[!] Error: {exc}")

        jittered_sleep(BEACON_INTERVAL)


if __name__ == "__main__":
    main()