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
    f.close()
    s.close()
    print(f"[{time.time()-t0:.1f}s] {label}: {r2.strip()}", flush=True)
    return r2


# Test A: After wait 1 gpio 10, set x=29, pull noblock twice, push both, handshake!
pa = [
    pio.wait(1, "gpio", 10),       # 0
    pio.set_("x", 29),             # 1: sentinel if TX FIFO empty
    pio.pull(0, 0),                # 2: pull noblock #1
    pio.mov("isr", "osr"),         # 3
    pio.push(),                    # 4
    pio.pull(0, 0),                # 5: pull noblock #2
    pio.mov("isr", "osr"),         # 6
    pio.push(),                    # 7
    pio.set_("pins", 0, delay=1),  # 8
    pio.jmp(0),                    # 9
]
test_l2("TA pull noblock after wait 1 gpio 10", {"i": pio.encode_le(pa), "seb": 10, "sh": True})
