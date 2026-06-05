from flask import Flask, request, jsonify
from datetime import datetime, timezone
import os
import uuid

app = Flask(__name__)

ORION_KEY = os.environ.get("ORION_KEY", "TROQUE-ESSA-CHAVE")
clients = {}
commands = {}
logs = []


def autorizado(req):
    token = req.headers.get("X-ORION-KEY", "")
    return token == ORION_KEY


def now():
    return datetime.now(timezone.utc).isoformat()


@app.route("/", methods=["GET"])
def home():
    return jsonify({"status": "online", "name": "ORION Server"})


@app.route("/register", methods=["POST"])
def register():
    if not autorizado(request):
        return jsonify({"error": "unauthorized"}), 401

    data = request.get_json(force=True)
    client_id = data.get("client_id") or str(uuid.uuid4())

    clients[client_id] = {
        "client_id": client_id,
        "usuario": data.get("usuario", "Desconhecido"),
        "pc": data.get("pc", "Desconhecido"),
        "ip_publico": request.headers.get("X-Forwarded-For", request.remote_addr),
        "ultimo_contato": now(),
        "status": "online"
    }

    commands.setdefault(client_id, [])
    return jsonify({"ok": True, "client_id": client_id})


@app.route("/heartbeat", methods=["POST"])
def heartbeat():
    if not autorizado(request):
        return jsonify({"error": "unauthorized"}), 401

    data = request.get_json(force=True)
    client_id = data.get("client_id")

    if client_id in clients:
        clients[client_id]["ultimo_contato"] = now()
        clients[client_id]["status"] = "online"

    return jsonify({"ok": True})


@app.route("/clients", methods=["GET"])
def list_clients():
    if not autorizado(request):
        return jsonify({"error": "unauthorized"}), 401

    return jsonify(list(clients.values()))


@app.route("/command", methods=["POST"])
def command():
    if not autorizado(request):
        return jsonify({"error": "unauthorized"}), 401

    data = request.get_json(force=True)
    client_id = data.get("client_id")
    action = data.get("action")

    if client_id not in clients:
        return jsonify({"error": "client_not_found"}), 404

    if action not in ["bloquear", "reiniciar", "desligar"]:
        return jsonify({"error": "invalid_action"}), 400

    cmd = {
        "id": str(uuid.uuid4()),
        "action": action,
        "created_at": now()
    }

    commands.setdefault(client_id, []).append(cmd)
    logs.append({"client_id": client_id, "action": action, "created_at": now()})

    return jsonify({"ok": True, "command": cmd})


@app.route("/poll/<client_id>", methods=["GET"])
def poll(client_id):
    if not autorizado(request):
        return jsonify({"error": "unauthorized"}), 401

    if client_id in clients:
        clients[client_id]["ultimo_contato"] = now()

    fila = commands.get(client_id, [])
    commands[client_id] = []

    return jsonify({"commands": fila})


@app.route("/logs", methods=["GET"])
def get_logs():
    if not autorizado(request):
        return jsonify({"error": "unauthorized"}), 401

    return jsonify(logs[-50:])


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
