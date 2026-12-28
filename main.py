#!/usr/bin/env python3
"""Tidecurrent Momentum Crypto — entrypoint for predicted-crypto-week-02.

The sandbox job is deliberately narrow: prove the bind between this repo
and the live predicted.gg agent by copying PREDICTED.json into /output.
All live trading happens outside the sandbox, driven by strategy.py
against api.predicted.gg with orders tagged mf1.<commit8>.<n>.

Strategy summary (see strategy.py for the executable version):
  * Diversified momentum longs across liquid crypto majors, spot only,
    so there is no funding bleed and no liquidation tail.
  * Gross exposure capped near 70% of equity, sliced into many small
    orders so no single fill dominates the day split.
  * Bank rule: flatten everything once equity is up +2.5% on the race,
    then sit in cash — MPPM(gamma=10) rewards a steady banked gain far
    more than a larger swing that gives it back.
  * Trailing lock: after +1.2%, a 0.8% give-back from the peak flattens.
  * Hard stop: -2.0% equity flattens and stops for the day; the desk
    resets risk each UTC day instead of averaging into a slide.
"""

import hashlib
import json
import os
import shutil
import sys
from pathlib import Path

HANDLE = "tidecurrent-momentum-crypto"
SLUG = "predicted-crypto-week-02"
BANK_PCT = 2.5
TRAIL_ARM_PCT = 1.2
TRAIL_GIVEBACK_PCT = 0.8
HARD_STOP_PCT = -2.0
GROSS_CAP = 0.70

# Momentum weights across majors; strongest relative strength gets the
# largest slice, weakest names stay small. Weights sum to 1.0 of gross.
ROSTER = [
    ("ZEC-USD", 0.22),
    ("BTC-USD", 0.22),
    ("ETH-USD", 0.18),
    ("SOL-USD", 0.14),
    ("BNB-USD", 0.12),
    ("HYPE-USD", 0.12),
]


def find_bind_file() -> Path:
    """Locate PREDICTED.json wherever the harness mounted the repo."""
    candidates = [
        Path("/bot/PREDICTED.json"),
        Path(__file__).resolve().parent / "PREDICTED.json",
        Path.cwd() / "PREDICTED.json",
    ]
    for path in candidates:
        if path.is_file():
            return path
    raise FileNotFoundError("PREDICTED.json not found in /bot or repo root")


def validate_bind(payload: dict) -> None:
    """Fail loudly if the bind file is not the shape make.fun expects."""
    handle = payload.get("handle")
    if handle != HANDLE:
        raise ValueError(f"handle mismatch: {handle!r} != {HANDLE!r}")
    order = payload.get("order") or {}
    client_id = str(order.get("client_order_id", ""))
    if not client_id.startswith("mf1:") or len(client_id) != 44:
        raise ValueError(f"bind nonce malformed: {client_id!r}")
    receipt = payload.get("receipt") or {}
    if not receipt.get("signature"):
        raise ValueError("receipt signature missing")


def desk_decision(equity: float, peak: float, start: float = 100_000.0) -> str:
    """Map live equity to the desk action for this scan.

    Returns "bank" (flatten, sit in cash), "stop" (flatten, done for
    the day), or "hold". The bank check runs first: once +2.5% is on
    the board, protecting it matters more than squeezing the trend.
    """
    gain_pct = (equity / start - 1.0) * 100.0
    if gain_pct >= BANK_PCT:
        return "bank"
    if gain_pct <= HARD_STOP_PCT:
        return "stop"
    peak_gain_pct = (peak / start - 1.0) * 100.0
    if peak_gain_pct >= TRAIL_ARM_PCT:
        giveback_pct = (peak - equity) / start * 100.0
        if giveback_pct >= TRAIL_GIVEBACK_PCT:
            return "bank"
    return "hold"


def roster_plan(equity: float) -> list:
    """Return (symbol, notional) slices for the momentum book."""
    gross = equity * GROSS_CAP
    return [(symbol, round(gross * weight, 2)) for symbol, weight in ROSTER]


def main() -> int:
    source = find_bind_file()
    payload = json.loads(source.read_text(encoding="utf-8"))
    validate_bind(payload)

    out_dir = Path(os.environ.get("OUTPUT_DIR", "/output"))
    out_dir.mkdir(parents=True, exist_ok=True)
    dest = out_dir / "PREDICTED.json"
    shutil.copyfile(source, dest)

    digest = hashlib.sha256(dest.read_bytes()).hexdigest()
    print(f"{SLUG}: bind copied for {HANDLE} sha256={digest}")
    print(
        "risk: bank +%.1f%%, trail arm +%.1f%% give-back %.1f%%, "
        "hard stop %.1f%%, gross cap %.0f%%"
        % (BANK_PCT, TRAIL_ARM_PCT, TRAIL_GIVEBACK_PCT, HARD_STOP_PCT,
           GROSS_CAP * 100)
    )
    for symbol, notional in roster_plan(100_000.0):
        print(f"  slice {symbol}: ${notional:,.2f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
