import json
import socket
import sys
import time

sys.path.insert(0, r"C:\Users\dtung\.gemini\antigravity-cli\brain\1029a5ba-384d-4411-a30d-d0596e795dff\scratch")
import pio


def build_l1():
    prog = [
        pio.set_("x", 15),
        pio.wait(1, "gpio", 11),
        pio.wait(0, "gpio", 11),
        pio.in_("pins", 1),
        pio.jmp(1, "x--"),
        pio.in_("null", 16),
        pio.push(),
        pio.jmp(0),
    ]
    return {"i": pio.encode_le(prog), "ib": 10, "sh": True}


def test_l2(label, l2_rx):
    t0 = time.time()
    s = socket.create_connection(("ctf.openpandora.tech", 18166), timeout=20)
    s.settimeout(30)
    s.recv(4096)
    s.sendall(b"672\n")
    f = s.makefile("r", encoding="utf-8", errors="replace")
    f.readline()
    s.sendall((json.dumps(build_l1()) + "\n").encode())
    r1 = f.readline()
    assert "success" in r1, f"L1 failed: {r1}"
    f.readline()
    s.sendall((json.dumps(l2_rx) + "\n").encode())
    r2 = f.readline()
    extra = ""
    if "success" in r2:
        extra = f.readline()
    f.close()
    s.close()
    print(f"[{time.time()-t0:.1f}s] {label}: {r2.strip()} {extra.strip()}", flush=True)
    return r2, extra


for d in [7, 8]:
    pb = [
        pio.mov("x", "null", "~", delay=d),  # 0
        pio.jmp(3, "pin"),                   # 1
        pio.jmp(1, "x--"),                   # 2
        pio.mov("isr", "x", "~"),            # 3
        pio.push(),                          # 4
        pio.set_("pins", 0, delay=1),        # 5
        pio.jmp(0),                          # 6
    ]
    r2, _ = test_l2(f"TB with delay={d}", {"i": pio.encode_le(pb), "j": 10, "seb": 10, "sh": True})
    if "success" in r2:
        break
