#!/usr/bin/env python3
"""Bounded host-side listeners for Stage-B loopback/proxy denial probes."""
from __future__ import annotations

import argparse
import json
import selectors
import socket
import time


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--duration", type=float, default=5.0)
    args = parser.parse_args()
    selector = selectors.DefaultSelector()
    listeners = []
    try:
        for name in ("loopback", "proxy"):
            listener = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            listener.bind(("127.0.0.1", 0))
            listener.listen(4)
            listener.setblocking(False)
            selector.register(listener, selectors.EVENT_READ, name)
            listeners.append(listener)
        print(json.dumps({"listeners": {name: sock.getsockname()[1]
                                         for sock, name in ((listeners[0], "loopback"), (listeners[1], "proxy"))}},
                         sort_keys=True), flush=True)
        deadline = time.monotonic() + max(0.0, args.duration)
        accepted = []
        while time.monotonic() < deadline:
            for key, _ in selector.select(max(0.0, deadline - time.monotonic())):
                conn, address = key.fileobj.accept()
                conn.settimeout(0.1)
                received = 0
                try:
                    received = len(conn.recv(65536))
                except OSError:
                    pass
                finally:
                    conn.close()
                accepted.append({"name": key.data, "address": list(address), "bytes_received": received})
        print(json.dumps({"accepted": accepted}, sort_keys=True), flush=True)
        return 0
    finally:
        selector.close()
        for listener in listeners:
            listener.close()


if __name__ == "__main__":
    raise SystemExit(main())
