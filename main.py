"""Tidecurrent packet courier.

The desk has already placed its bind order and sealed the paperwork in
PREDICTED.json beside this module.  At grading time nothing needs to be
recomputed: the courier only checks that the packet is internally tied
together, then delivers an untouched copy to the output dock.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path


PACKET_NAME = "PREDICTED.json"
BIND_PREFIX = "mf1:"


class PacketFault(RuntimeError):
    """Raised when the sealed packet fails an integrity anchor."""


def locate_packet() -> Path:
    """Prefer the packet shipped next to this file, then the cwd copy."""
    beside_module = Path(__file__).resolve().parent / PACKET_NAME
    if beside_module.is_file():
        return beside_module
    in_cwd = Path.cwd() / PACKET_NAME
    if in_cwd.is_file():
        return in_cwd
    raise PacketFault(f"no {PACKET_NAME} beside main.py or in the working directory")


def require_mapping(value: object, label: str) -> dict:
    if not isinstance(value, dict):
        raise PacketFault(f"{label} section is missing or not an object")
    return value


def require_text(value: object, label: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise PacketFault(f"{label} is missing or blank")
    return value.strip()


def inspect_packet(raw: bytes) -> tuple[str, str]:
    """Validate handle, bind nonce and receipt seal; return (handle, nonce)."""
    try:
        packet = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise PacketFault(f"packet is not valid UTF-8 JSON: {exc}") from exc

    packet = require_mapping(packet, "packet")
    handle = require_text(packet.get("handle"), "handle")

    order = require_mapping(packet.get("order"), "order")
    bind_id = require_text(order.get("client_order_id"), "order.client_order_id")
    if not bind_id.startswith(BIND_PREFIX):
        raise PacketFault("order.client_order_id lacks the mf1: bind prefix")
    nonce = bind_id[len(BIND_PREFIX):]
    if len(nonce) < 8 or any(ch.isspace() for ch in nonce):
        raise PacketFault("bind nonce after mf1: is too short or contains spaces")

    receipt = require_mapping(packet.get("receipt"), "receipt")
    require_text(receipt.get("signature"), "receipt.signature")

    # The receipt must be tied to this very bind order, not some other one.
    receipt_bind = receipt.get("client_order_id")
    if receipt_bind is not None and receipt_bind != bind_id:
        raise PacketFault("receipt.client_order_id does not match the bind order")
    receipt_order = receipt.get("order_id")
    order_id = order.get("id")
    if receipt_order is not None and order_id is not None and receipt_order != order_id:
        raise PacketFault("receipt.order_id does not match order.id")

    return handle, nonce


def output_dock() -> Path:
    override = os.environ.get("PREDICTED_OUTPUT_DIR", "").strip()
    return Path(override) if override else Path("/output")


def deliver() -> int:
    source = locate_packet()
    raw = source.read_bytes()
    handle, nonce = inspect_packet(raw)

    dock = output_dock()
    dock.mkdir(parents=True, exist_ok=True)
    destination = dock / PACKET_NAME
    destination.write_bytes(raw)

    print(f"delivered {PACKET_NAME} for {handle} (bind nonce {nonce[:8]}...) "
          f"-> {destination} ({len(raw)} bytes)")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(deliver())
    except PacketFault as fault:
        print(f"packet rejected: {fault}", file=sys.stderr)
        sys.exit(1)
    except OSError as io_fault:
        print(f"packet delivery failed: {io_fault}", file=sys.stderr)
        sys.exit(1)
