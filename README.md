# Byzantine Fault Tolerant Private Blockchain for Secure Supply Chain Ledger

This project is a private, permissioned blockchain for supply chain product tracking that uses Practical Byzantine Fault Tolerance (PBFT) to tolerate malicious nodes and ensure consistency and immutability.

## Features
- PBFT consensus (Pre-Prepare → Prepare → Commit) in a simulated network
- Roles: Manufacturer, Supplier, Distributor, Retailer, Auditor
- Digital signatures (ECDSA) for transactions
- Hash-linked blocks (SHA-256) for immutability
- Web dashboard for product tracking and logs
- Malicious behavior simulation: fake transactions, dropped/delayed messages

## Tech Stack
- Backend: Python + Flask
- Consensus: PBFT (custom implementation)
- Crypto: SHA-256, ECDSA (`ecdsa` library)
- Frontend: HTML, CSS, JavaScript
- Data persistence: JSON files

## Run Locally
1. Create venv and install deps:
   - `python -m venv venv`
   - `./venv/Scripts/Activate.ps1`
   - `pip install flask ecdsa`
2. Start server:
   - `python app.py`
3. Open dashboard:
   - Visit `http://localhost:5000/`

## PBFT Parameters
- Network size `N`
- Fault tolerance `f = floor((N - 1) / 3)`
- Commits required: `2f + 1`

## Project Structure
```
cloud/
  app.py
  README.md
  pbft/
    __init__.py
    crypto.py
    blockchain.py
    node.py
    network.py
  data/
    ledger.json
  templates/
    index.html
  static/
    style.css
    app.js
```

## Notes
- This is a pedagogical prototype: message passing is simulated synchronously inside the process for clarity.
- In production, nodes would communicate over secure channels (RPC/WebSocket) with identity management and persistence.