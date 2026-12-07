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


# Test 1: Push ONLY [W0] (1 word) and HALT!
p1 = [
    pio.mov("x", "null", "~", delay=7),   # 0
    pio.mov("y", "y"),                    # 1
    pio.jmp(4, "pin"),                    # 2
    pio.jmp(2, "x--"),                    # 3
    pio.mov("isr", "x", "~"),             # 4
    pio.push(),                           # 5
    pio.jmp(6),                           # 6: HALT
]
test_l2("Only [W0]", {"i": pio.encode_le(p1), "j": 10, "seb": 10, "sh": True})

# Test 2: Push ONLY [13, W1] (2 words) and HALT!
p2 = [
    pio.wait(1, "gpio", 10),              # 0
    pio.set_("x", 13),                    # 1
    pio.mov("isr", "x"),                  # 2
    pio.push(),                           # 3
    pio.set_("pins", 0, delay=2),         # 4: +1 cyc to match jmp
    pio.mov("x", "null", "~", delay=7),   # 5
    pio.mov("y", "y"),                    # 6
    pio.jmp(9, "pin"),                    # 7
    pio.jmp(7, "x--"),                    # 8
    pio.mov("isr", "x", "~"),             # 9
    pio.push(),                           # 10
    pio.jmp(11),                          # 11: HALT
]
test_l2("Only [13, W1]", {"i": pio.encode_le(p2), "j": 10, "seb": 10, "sh": True})

# Test 3: Push ONLY [13, 14, W2] (3 words) and HALT!
p3 = [
    pio.wait(1, "gpio", 10),
    pio.set_("x", 13),
    pio.mov("isr", "x"),
    pio.push(),
    pio.set_("pins", 0, delay=1),
    pio.wait(1, "gpio", 10),
    pio.set_("x", 14),
    pio.mov("isr", "x"),
    pio.push(),
    pio.set_("pins", 0, delay=2),
    pio.mov("x", "null", "~", delay=7),   # 10
    pio.mov("y", "y"),                    # 11
    pio.jmp(14, "pin"),                   # 12
    pio.jmp(12, "x--"),                   # 13
    pio.mov("isr", "x", "~"),             # 14
    pio.push(),                           # 15
    pio.jmp(16),                          # 16: HALT
]
test_l2("Only [13, 14, W2]", {"i": pio.encode_le(p3), "j": 10, "seb": 10, "sh": True})
