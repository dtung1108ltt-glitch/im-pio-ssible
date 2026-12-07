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


# Test 1: Zero pushes, just handshake pin 10!
p1 = [
    pio.wait(1, "gpio", 10),
    pio.set_("pins", 0, delay=1),
    pio.jmp(0),
]
test_l2("T1 zero pushes (handshake only)", {"i": pio.encode_le(p1), "seb": 10, "sh": True})

# Test 2: Pull from our TX FIFO (noblock) after handshake, push 8 times!
p2 = [
    pio.set_("y", 7),
    pio.pull(0, 0),            # 1: pull noblock (if empty, copies X to OSR!)
    pio.mov("isr", "osr"),     # 2
    pio.push(),                # 3
    pio.jmp(1, "y--"),         # 4
    pio.jmp(5),                # 5: HALT
]
test_l2("T2 pull from our TX FIFO", {"i": pio.encode_le(p2), "sh": True})

# Test 3: Measure W0..W3 and push EACH one twice -> [W0, W0, W1, W1, W2, W2, W3, W3]
p3 = [
    pio.mov("x", "null", "~", delay=7),   # 0
    pio.mov("y", "y"),                    # 1
    pio.jmp(4, "pin"),                    # 2
    pio.jmp(2, "x--"),                    # 3
    pio.mov("isr", "x", "~"),             # 4
    pio.push(),                           # 5: push Wk (1st time)
    pio.mov("isr", "x", "~"),             # 6
    pio.push(),                           # 7: push Wk (2nd time)
    pio.set_("pins", 0, delay=1),         # 8
    pio.jmp(0),                           # 9
]
test_l2("T3 push [W0,W0,W1,W1,W2,W2,W3,W3]", {"i": pio.encode_le(p3), "j": 10, "seb": 10, "sh": True})
