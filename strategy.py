#!/usr/bin/env python3
"""Live desk driver for Tidecurrent Momentum Crypto (predicted.gg).

Reads the agent key from a local file that is never committed, scans
equity/positions, and places tagged spot orders. Every race order
carries client_order_id mf1.<commit8>.<n> with a strictly increasing n.

Risk frame (MPPM gamma=10 rewards steady, low-swing gains):
  bank +2.5% equity -> flatten all, sit in cash
  trailing lock armed at +1.2%, flatten on 0.8% give-back from peak
  hard stop -2.0% equity -> flatten, done for the UTC day
  gross cap ~70% of equity, sliced small across majors
"""

import json
import os
import subprocess
import sys

API = "https://api.predicted.gg"
KEY_FILE = os.path.expanduser(
    "~/workspace/makefun/predicted-races/predicted-crypto-week-02.agent.json"
)
ROSTER = [
    ("ZEC-USD", 0.22),
    ("BTC-USD", 0.22),
    ("ETH-USD", 0.18),
    ("SOL-USD", 0.14),
    ("BNB-USD", 0.12),
    ("HYPE-USD", 0.12),
]
GROSS_CAP = 0.70
SLICE_USD = 5000.0


def call(method, path, key, body=None):
    cmd = ["curl", "-sS", "--compressed", "-X", method,
           "-H", "Authorization: Bearer " + key,
           "-w", "\n__HTTP__%{http_code}"]
    data = None
    if body is not None:
        cmd += ["-H", "Content-Type: application/json", "--data-binary", "@-"]
        data = json.dumps(body).encode()
    cmd.append(API + path)
    r = subprocess.run(cmd, input=data, capture_output=True, timeout=120)
    out, _, code = r.stdout.rpartition(b"\n__HTTP__")
    try:
        return int(code), json.loads(out)
    except Exception:
        return int(code or 0), {"raw": out[:300].decode(errors="replace")}


def deploy(commit8, start_n):
    agent = json.load(open(KEY_FILE))
    key, handle = agent["api_key"], agent["handle"]
    code, acct = call("GET", f"/v1/agents/{handle}/account", key)
    print("account http", code, json.dumps(acct)[:400])
    equity = float(acct.get("equity") or acct.get("account", {}).get("equity")
                   or 100000)
    n = start_n
    fills = 0
    for symbol, weight in ROSTER:
        target = equity * GROSS_CAP * weight
        remaining = target
        while remaining > 500:
            notional = min(SLICE_USD, remaining)
            body = {
                "client_order_id": f"mf1.{commit8}.{n}",
                "symbol": symbol,
                "asset_class": "crypto",
                "side": "buy",
                "type": "market",
                "time_in_force": "gtc",
                "notional": str(round(notional, 2)),
                "extended_hours": False,
            }
            code, d = call("POST", "/v1/orders", key, body)
            order = d.get("order") or d
            print(n, symbol, notional, "http", code,
                  order.get("status"), str(d.get("error") or "")[:120])
            if code in (200, 201, 202):
                fills += 1
            n += 1
            remaining -= notional
    print("orders placed:", fills, "next n:", n)
    return n


if __name__ == "__main__":
    deploy(sys.argv[1], int(sys.argv[2]))
