"""
Encrypted HTTP Beacon Demonstration Server.

This project is intended for authorized cybersecurity
laboratory and educational use.

The server receives encrypted demo check-ins and records
beacon activity for basic monitoring and detection analysis.
It does not provide remote command execution.
"""

from datetime import datetime, timedelta
from pathlib import Path
import json

from flask import Flask, jsonify, render_template, request

from server import db
from common.crypto import decrypt


BASE_DIR = Path(__file__).resolve().parent.parent

app = Flask(
    __name__,
    template_folder=str(BASE_DIR / "templates")
)


def agent_stale(last_seen_str, minutes=2):
    """Determine whether an agent has stopped checking in."""

    try:
        last_seen = datetime.strptime(
            last_seen_str,
            "%Y-%m-%d %H:%M:%S"
        )

        return datetime.utcnow() - last_seen > timedelta(
            minutes=minutes
        )

    except (ValueError, TypeError):
        return True


@app.route("/")
def index():
    """Display the monitoring dashboard."""
    return render_template("dashboard.html")


@app.route("/agents")
def agents_page():
    """Display registered demo agents."""
    return render_template("agents.html")


@app.route("/api/checkin", methods=["POST"])
def api_checkin():
    """
    Receive an encrypted demo beacon.

    The payload contains basic lab information such as:
    agent ID, hostname and platform.
    """

    body = request.get_json(
        force=True,
        silent=True
    ) or {}

    ciphertext = body.get("data")

    if not ciphertext:
        return jsonify(
            {"error": "Missing encrypted payload"}
        ), 400

    try:
        decrypted_json = decrypt(ciphertext)
        payload = json.loads(decrypted_json)

    except Exception:
        return jsonify(
            {"error": "Invalid encrypted payload"}
        ), 400

    agent_id = payload.get("agent_id")

    if not agent_id:
        return jsonify(
            {"error": "Missing agent_id"}
        ), 400

    ip_address = request.remote_addr or "unknown"

    db.upsert_agent(
        agent_id,
        payload.get("hostname", "unknown"),
        payload.get("platform", "unknown"),
        ip_address,
    )

    db.record_beacon(agent_id)

    return jsonify({
        "status": "ok",
        "message": "Demo beacon received"
    })


@app.route("/api/agents", methods=["GET"])
def api_agents():
    """Return agent information and beacon statistics."""

    agents = db.list_agents()

    for agent in agents:

        agent["online"] = not agent_stale(
            agent.get("last_seen")
        )

        stats = db.get_beacon_statistics(
            agent["agent_id"]
        )

        agent["average_interval"] = stats[
            "average_interval"
        ]

        agent["minimum_interval"] = stats[
            "minimum_interval"
        ]

        agent["maximum_interval"] = stats[
            "maximum_interval"
        ]

        agent["std_deviation"] = stats[
            "std_deviation"
        ]

        agent["risk"] = stats["risk"]

    return jsonify(agents)


@app.route("/health")
def health():
    """Simple health check endpoint."""
    return jsonify({
        "status": "healthy",
        "project": "Encrypted HTTP Beacon Demonstration"
    })


def create_app():
    """Initialize the application database."""
    db.init_db()
    return app


if __name__ == "__main__":
    create_app()
    app.run(
        host="127.0.0.1",
        port=8080,
        debug=False
    )