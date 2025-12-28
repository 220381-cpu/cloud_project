import os
import json
from flask import Flask, jsonify, request, render_template

from pbft.crypto import generate_keypair, sign
from pbft.blockchain import Ledger, Transaction
from pbft.network import Network
from pbft.node import Node

# Participants in the consortium
PARTICIPANTS = [
    "Manufacturer",
    "Supplier",
    "Distributor",
    "Retailer",
    "Auditor",
]

DATA_DIR = os.path.join(os.path.dirname(__file__), "data")
LEDGER_PATH = os.path.join(DATA_DIR, "ledger.json")

app = Flask(__name__)

# Global state
ledger = Ledger()
network = Network()

# Crypto keys per participant
signing_keys = {}
verifying_keys = {}

# Simple membership tokens (demo). In production, use proper IAM.
member_tokens = {}


def ensure_data_dir():
  os.makedirs(DATA_DIR, exist_ok=True)
  if not os.path.exists(LEDGER_PATH):
    with open(LEDGER_PATH, "w", encoding="utf-8") as f:
      json.dump({"blocks": [], "pending": []}, f, indent=2)


def save_ledger():
  with open(LEDGER_PATH, "w", encoding="utf-8") as f:
    json.dump(ledger.to_dict(), f, indent=2)


def init_network():
  # Generate keys and demo tokens for each participant
  for role in PARTICIPANTS:
    sk, vk = generate_keypair()
    signing_keys[role] = sk
    verifying_keys[role] = vk
    member_tokens[role] = f"demo-{role}"
  network.verifying_keys = verifying_keys
  # Create nodes for each participant
  node_id = 1
  for role in PARTICIPANTS:
    node = Node(node_id=node_id, role=role, verifying_key=verifying_keys[role], network=network, ledger=ledger)
    network.register(node)
    node_id += 1


def fault_tolerance():
  N = len(network.nodes)
  return (N - 1) // 3


def require_membership(sender_role: str) -> bool:
  token = request.headers.get('X-Token', '')
  return token == member_tokens.get(sender_role, None)


@app.route("/")
def index():
  return render_template("index.html")


@app.route("/api/ledger", methods=["GET"]) 
def get_ledger():
  return jsonify(ledger.to_dict())


@app.route("/api/transaction", methods=["POST"]) 
def add_transaction():
  data = request.get_json(force=True)
  try:
    product_id = data["product_id"]
    sender = data["from"]
    recipient = data["to"]
    quantity = int(data["quantity"])
    timestamp = data.get("timestamp", "")
  except Exception:
    return jsonify({"error": "Invalid request body"}), 400

  if sender not in signing_keys:
    return jsonify({"error": "Unknown sender role"}), 400
  if not require_membership(sender):
    return jsonify({"error": "Unauthorized"}), 403

  message = f"{product_id}|{sender}|{recipient}|{quantity}|{timestamp}"
  signature = sign(signing_keys[sender], message)
  tx = Transaction(product_id, sender, recipient, quantity, timestamp, signature)
  ledger.add_transaction(tx)
  save_ledger()
  # After adding transaction, trigger block proposal
  # In a real PBFT, this would be done by the primary node on a timer or threshold.
  # For this demo, we trigger immediately after any transaction for responsiveness.
  propose_block()
  return jsonify({"status": "pending", "tx": tx.to_dict()})


@app.route("/api/consensus/propose", methods=["POST"]) 
def propose_block():
  # Simple leader: first registered node
  if not network.nodes:
    return jsonify({"error": "No nodes in network"}), 500
  leader = network.nodes[0]
  f = fault_tolerance()
  block = ledger.create_block()
  leader.propose_block(block, f)
  save_ledger()
  return jsonify({"status": "proposed", "block": block.to_dict(), "f": f})


@app.route("/api/simulate", methods=["POST"]) 
def simulate_behavior():
  data = request.get_json(force=True)
  role = data.get("role")
  behavior = data.get("behavior")
  enabled = bool(data.get("enabled", True))
  target = next((n for n in network.nodes if n.role == role), None)
  if not target:
    return jsonify({"error": "Unknown role"}), 400
  if not require_membership(role):
    return jsonify({"error": "Unauthorized"}), 403
  target.set_behavior(behavior, enabled)
  return jsonify({"status": "ok", "role": role, "behavior": behavior, "enabled": enabled})


@app.route("/api/nodes", methods=["GET"]) 
def get_nodes():
  return jsonify({
    "nodes": [
      {
        "id": n.node_id,
        "role": n.role,
        "malicious": n.malicious,
        "isolated": getattr(n, 'isolated', False),
      } for n in network.nodes
    ]
  })

@app.route("/api/detections", methods=["GET"]) 
def get_detections():
  return jsonify({ "events": network.detections })

@app.route("/api/isolate", methods=["POST"]) 
def isolate_node():
  data = request.get_json(force=True)
  requester = data.get("requested_by")
  target_role = data.get("target_role")
  reason = data.get("reason", "manual")
  if not require_membership(requester):
    return jsonify({"error": "Unauthorized"}), 403
  target = next((n for n in network.nodes if n.role == target_role), None)
  if not target:
    return jsonify({"error": "Unknown target role"}), 400
  target.isolated = True
  network.detections.append({
    "offender_id": target.node_id,
    "offender_role": target.role,
    "detector_id": -1,
    "detector_role": requester,
    "type": "manual_isolation",
    "info": reason,
  })
  return jsonify({"status": "isolated", "role": target_role})

@app.route("/api/node_ledger", methods=["GET"]) 
def node_ledger():
  role = request.args.get("role")
  target = next((n for n in network.nodes if n.role == role), None)
  if not target:
    return jsonify({"error": "Unknown role"}), 400
  return jsonify({
    "role": role,
    "isolated": getattr(target, 'isolated', False),
    "malicious": target.malicious,
    "ledger": ledger.to_dict(),
  })

if __name__ == "__main__":
    ensure_data_dir()
    init_network()
    app.run(host="0.0.0.0", port=5000, debug=True)