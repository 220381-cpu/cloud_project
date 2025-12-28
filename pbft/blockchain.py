from dataclasses import dataclass, field
from typing import List, Dict, Any
import json
import time
import os

from .crypto import sha256


# Transaction class
@dataclass
class Transaction:
    product_id: str
    sender: str
    recipient: str
    quantity: int
    timestamp: float
    signature: str

    def message(self) -> str:
        return f"{self.product_id}|{self.sender}|{self.recipient}|{self.quantity}|{self.timestamp}"

# Block class
@dataclass
class Block:
    block_id: int
    previous_hash: str
    timestamp: float
    transactions: List[Transaction]
    hash: str

# Ledger class
class Ledger:
    def __init__(self):
        self.blocks: List[Block] = []
        self.pending: List[Transaction] = []
        # Ownership map for lifecycle and double-spend detection
        self.ownership: Dict[str, str] = {}

    def last_hash(self) -> str:
        return self.blocks[-1].hash if self.blocks else "0"  # Genesis hash

    def to_dict(self) -> Dict[str, Any]:
        return {
            "blocks": [
                {
                    "block_id": b.block_id,
                    "previous_hash": b.previous_hash,
                    "timestamp": b.timestamp,
                    "transactions": [
                        {
                            "product_id": t.product_id,
                            "sender": t.sender,
                            "recipient": t.recipient,
                            "quantity": t.quantity,
                            "timestamp": t.timestamp,
                            "signature": t.signature,
                        }
                        for t in b.transactions
                    ],
                    "hash": b.hash,
                }
                for b in self.blocks
            ],
            "pending": [
                {
                    "product_id": t.product_id,
                    "sender": t.sender,
                    "recipient": t.recipient,
                    "quantity": t.quantity,
                    "timestamp": t.timestamp,
                    "signature": t.signature,
                }
                for t in self.pending
            ],
            "ownership": self.ownership,
        }

    def save(self, path: str):
        with open(path, "w") as f:
            json.dump(self.to_dict(), f, indent=2)

    def add_transaction(self, tx: Transaction):
        self.pending.append(tx)

    def allowed_transition(self, product_id: str, sender: str, recipient: str) -> bool:
        # Define allowed transitions in the supply chain
        # Manufacturer --(sells)--> Supplier --(sells)--> Distributor --(sells)--> Retailer --(sells)--> Consumer
        # Each step also implies ownership transfer.

        current_owner = self.ownership.get(product_id)

        # If product is new, only a Manufacturer can initiate
        if current_owner is None:
            return sender == "Manufacturer" and recipient == "Supplier"

        # Define valid transitions from current owner's role
        if current_owner == "Manufacturer":
            return sender == "Manufacturer" and recipient == "Supplier"
        elif current_owner == "Supplier":
            return sender == "Supplier" and recipient == "Distributor"
        elif current_owner == "Distributor":
            return sender == "Distributor" and recipient == "Retailer"
        elif current_owner == "Retailer":
            return sender == "Retailer" and recipient == "Consumer"
        elif current_owner == "Consumer":
            # Consumers can't transfer ownership in this model. Or perhaps to another consumer (P2P)?
            # For now, let's assume consumer is the end of the line for ownership transfer.
            return False
        return False

    def validate_tx_with(self, tx: Transaction, temp_ownership: Dict[str, str]) -> bool:
        # If product not yet in ownership, only Manufacturer can originate
        if tx.product_id not in temp_ownership:
            return tx.sender == "Manufacturer" and self.allowed_transition(tx.product_id, tx.sender, tx.recipient)
        # Otherwise, sender must be current owner and transition must be allowed
        current_owner = temp_ownership.get(tx.product_id)
        return current_owner == tx.sender and self.allowed_transition(tx.product_id, tx.sender, tx.recipient)

    def validate_block(self, block: Block) -> bool:
        # Simulate applying transactions to detect invalid lifecycle or double-spend
        temp: Dict[str, str] = dict(self.ownership)
        for tx in block.transactions:
            if not self.validate_tx_with(tx, temp):
                return False
            # Apply ownership change
            temp[tx.product_id] = tx.recipient
        return True

    def create_block(self) -> Block:
        block_id = len(self.blocks) + 1
        previous_hash = self.last_hash()
        timestamp = time.time()
        # Compute block hash from contents
        block_content = f"{block_id}|{previous_hash}|{timestamp}|" + "|".join(
            t.message() for t in self.pending
        )
        block_hash = sha256(block_content)
        block = Block(block_id, previous_hash, timestamp, list(self.pending), block_hash)
        return block

    def append_block(self, block: Block):
        # Basic structural checks
        if block.previous_hash != self.last_hash():
            raise ValueError("Invalid previous hash")
        # Recompute hash and compare
        recomputed_content = f"{block.block_id}|{block.previous_hash}|{block.timestamp}|" + "|".join(
            t.message() for t in block.transactions
        )
        if sha256(recomputed_content) != block.hash:
            raise ValueError("Invalid block hash")
        # Business rule validation: lifecycle and double-spend
        if not self.validate_block(block):
            raise ValueError("Invalid block business rules: lifecycle or double-spend detected")
        # Apply ownership changes
        for tx in block.transactions:
            self.ownership[tx.product_id] = tx.recipient
        # Append block and clear pending
        self.blocks.append(block)
        self.pending.clear()