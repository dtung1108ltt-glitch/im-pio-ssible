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


# Probe A: [13, 14, 15, W3, W4, W5, W6, W7]
pa = [
    # W0 = 13
    pio.wait(1, "gpio", 10),
    pio.set_("x", 13),
    pio.mov("isr", "x"),
    pio.push(),
    pio.set_("pins", 0, delay=1),
    # W1 = 14
    pio.wait(1, "gpio", 10),
    pio.set_("x", 14),
    pio.mov("isr", "x"),
    pio.push(),
    pio.set_("pins", 0, delay=1),
    # W2 = 15
    pio.wait(1, "gpio", 10),
    pio.set_("x", 15),
    pio.mov("isr", "x"),
    pio.push(),
    pio.set_("pins", 0, delay=2),   # +1 cyc to match jmp 15!
    # Loop for W3..W7 (starts at 15):
    pio.mov("x", "null", "~", delay=7),   # 15
    pio.mov("y", "y"),                    # 16
    pio.jmp(19, "pin"),                   # 17
    pio.jmp(17, "x--"),                   # 18
    pio.mov("isr", "x", "~"),             # 19
    pio.push(),                           # 20
    pio.set_("pins", 0, delay=1),         # 21
    pio.jmp(15),                          # 22
]
test_l2("PA [13, 14, 15, W3..W7]", {"i": pio.encode_le(pa), "j": 10, "seb": 10, "sh": True})

# Probe B: [W0, W1, 15, W3, W4, W5, W6, W7]
# Use y = 1 (2 measured words: W0, W1), then W2 = 15, then W3..W7 measured!
pb = [
    pio.set_("y", 1),                     # 0: 2 words (W0, W1)
    pio.mov("x", "null", "~", delay=7),   # 1: loop 0..1
    pio.mov("isr", "null"),               # 2: +1 cyc (9 cyc total)
    pio.jmp(5, "pin"),                    # 3
    pio.jmp(3, "x--"),                    # 4
    pio.mov("isr", "x", "~"),             # 5
    pio.push(),                           # 6
    pio.set_("pins", 0, delay=1),         # 7
    pio.jmp(1, "y--"),                    # 8
    # W2 = 15
    pio.wait(1, "gpio", 10),              # 9
    pio.set_("x", 15),                    # 10
    pio.mov("isr", "x"),                  # 11
    pio.push(),                           # 12
    pio.set_("pins", 0, delay=2),         # 13: +1 cyc to match jmp 14
    # W3..W7 measured (starts at 14)
    pio.mov("x", "null", "~", delay=7),   # 14
    pio.mov("y", "y"),                    # 15
    pio.jmp(18, "pin"),                   # 16
    pio.jmp(16, "x--"),                   # 17
    pio.mov("isr", "x", "~"),             # 18
    pio.push(),                           # 19
    pio.set_("pins", 0, delay=1),         # 20
    pio.jmp(14),                          # 21
]
test_l2("PB [W0, W1, 15, W3..W7]", {"i": pio.encode_le(pb), "j": 10, "seb": 10, "sh": True})
