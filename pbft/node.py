from typing import Dict, List

from .blockchain import Ledger, Block, Transaction
from .crypto import verify


class Node:
    def __init__(self, node_id: int, role: str, verifying_key, network, ledger: Ledger):
        self.node_id = node_id
        self.role = role
        # remove per-node vk; use network-wide verifying keys per participant
        self.network = network
        self.ledger = ledger

        # PBFT state
        self.prepares: Dict[str, List[int]] = {}
        self.commits: Dict[str, List[int]] = {}

        # Simulation behaviors
        self.malicious: Dict[str, bool] = {
            "drop_messages": False,
            "fake_prepare": False,
            "fake_commit": False,
        }
        # Isolation flag
        self.isolated: bool = False

    def set_behavior(self, behavior_name: str, enabled: bool):
        if behavior_name in self.malicious:
            self.malicious[behavior_name] = enabled

    def validate_block(self, block: Block) -> bool:
        # Verify all transaction signatures using per-sender verifying keys
        for tx in block.transactions:
            vk = self.network.verifying_keys.get(tx.sender)
            if vk is None:
                return False
            if not verify(vk, tx.message(), tx.signature):
                return False
        # Verify previous hash compatibility
        if block.previous_hash != self.ledger.last_hash():
            return False
        # Verify block hash
        if block.compute_hash() != block.hash:
            return False
        # Enforce business rules: lifecycle and double-spend validation
        if not self.ledger.validate_block(block):
            return False
        return True

    def propose_block(self, block: Block, f: int):
        # Leader broadcasts pre-prepare
        self.network.broadcast_preprepare(self, block)
        # NOTE: message exchange occurs synchronously in receive_* methods
        # After prepares collected, if threshold, commit
        digest = block.hash
        prepares_count = len(set(self.prepares.get(digest, [])))
        if prepares_count >= 2 * f:
            self.network.broadcast_commit(self, block)
        # After commits collected, finalize block append
        commits_count = len(set(self.commits.get(digest, [])))
        if commits_count + 1 >= 2 * f + 1:  # +1 includes leader implicitly
            try:
                self.ledger.append_block(block)
            except ValueError as e:
                print(f"Node {self.node_id} detected invalid block from leader: {e}")

    def receive_preprepare(self, leader: "Node", block: Block):
        if self.isolated:
            return
        digest = block.hash
        if self.malicious.get("drop_messages"):
            return
        if self.validate_block(block):
            # Honest node broadcasts prepare
            if not self.malicious.get("fake_prepare"):
                self.network.broadcast_prepare(self, block)
            else:
                # Fake prepare for the wrong digest (ignored by others)
                self.network.broadcast_prepare(self, Block(block.block_id, block.previous_hash, block.timestamp, block.transactions, block.nonce, "fake"))
        else:
            # Invalid pre-prepare detected
            self.network.log_detection(leader, self, "invalid_preprepare")

    def receive_prepare(self, sender: "Node", block: Block):
        if self.isolated:
            return
        digest = block.hash
        if self.malicious.get("drop_messages"):
            return
        # Accept prepare only if valid
        if self.validate_block(block):
            self.prepares.setdefault(digest, []).append(sender.node_id)
            # If threshold reached, broadcast commit
            f = self._fault_tolerance()
            if len(set(self.prepares.get(digest, []))) >= 2 * f:
                if not self.malicious.get("fake_commit"):
                    self.network.broadcast_commit(self, block)
                else:
                    # Fake commit for wrong digest
                    self.network.broadcast_commit(self, Block(block.block_id, block.previous_hash, block.timestamp, block.transactions, block.nonce, "fake"))
        else:
            # Invalid prepare detected
            self.network.log_detection(sender, self, "invalid_prepare")

    def receive_commit(self, sender: "Node", block: Block):
        if self.isolated:
            return
        digest = block.hash
        if self.malicious.get("drop_messages"):
            return
        # Accept commit only if valid
        if self.validate_block(block):
            self.commits.setdefault(digest, []).append(sender.node_id)
            f = self._fault_tolerance()
            if len(set(self.commits.get(digest, []))) + 1 >= 2 * f + 1:  # +1 includes self
                try:
                    self.ledger.append_block(block)
                except ValueError as e:
                    print(f"Node {self.node_id} detected invalid block from sender {sender.node_id}: {e}")
        else:
            # Invalid commit detected
            self.network.log_detection(sender, self, "invalid_commit")

    def _fault_tolerance(self) -> int:
        # Given network size N, PBFT tolerates f = floor((N - 1) / 3)
        N = len(self.network.nodes)
        return (N - 1) // 3