from typing import List, Dict, Any


class Network:
    """A simple in-process network to broadcast messages among nodes.
    For demonstration purposes, calls are synchronous.
    """

    def __init__(self):
        self.nodes: List["Node"] = []
        self.verifying_keys: Dict[str, Any] = {}
        # Detection log and flags
        self.detections: List[Dict[str, Any]] = []

    def register(self, node: "Node"):
        self.nodes.append(node)

    def log_detection(self, offender: "Node", detector: "Node", dtype: str, info: str = ""):
        event = {
            "offender_id": offender.node_id,
            "offender_role": offender.role,
            "detector_id": detector.node_id,
            "detector_role": detector.role,
            "type": dtype,
            "info": info,
        }
        self.detections.append(event)
        # Immediate isolation for demo
        offender.isolated = True

    def broadcast_preprepare(self, leader: "Node", block):
        if getattr(leader, 'isolated', False):
            return
        for n in self.nodes:
            if getattr(n, 'isolated', False):
                continue
            n.receive_preprepare(leader, block)

    def broadcast_prepare(self, sender: "Node", block):
        if getattr(sender, 'isolated', False):
            return
        for n in self.nodes:
            if n is sender:
                continue
            if getattr(n, 'isolated', False):
                continue
            n.receive_prepare(sender, block)

    def broadcast_commit(self, sender: "Node", block):
        if getattr(sender, 'isolated', False):
            return
        for n in self.nodes:
            if n is sender:
                continue
            if getattr(n, 'isolated', False):
                continue
            n.receive_commit(sender, block)