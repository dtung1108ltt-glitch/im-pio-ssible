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


def make_bsearch(n_dummy):
    # First n_dummy words: wait for pin 10 == 1, push 13, set pins 0 [1]
    # Remaining words: measure with 9-cycle pre-loop!
    return [
        pio.set_("y", n_dummy - 1),           # 0: n_dummy iterations
        pio.wait(1, "gpio", 10),              # 1: wait for pin 10 == 1
        pio.set_("x", 13),                    # 2
        pio.mov("isr", "x"),                  # 3
        pio.push(),                           # 4: push 13
        pio.set_("pins", 0, delay=1),         # 5: handshake
        pio.jmp(1, "y--"),                    # 6: loop n_dummy times
        # Now measure remaining words (note: 1 cyc jmp 1 already ran on fallthrough, matching jmp 7 below!)
        pio.mov("x", "null", "~", delay=7),   # 7: 8 cyc
        pio.mov("y", "y"),                    # 8: +1 = 9 cyc
        pio.jmp(11, "pin"),                   # 9
        pio.jmp(9, "x--"),                    # 10
        pio.mov("isr", "x", "~"),             # 11
        pio.push(),                           # 12
        pio.set_("pins", 0, delay=1),         # 13
        pio.jmp(7),                           # 14
    ]


for n in [1, 2, 3]:
    res = test_l2(f"Dummy 0..{n-1}, measure {n}..7", {"i": pio.encode_le(make_bsearch(n)), "j": 10, "seb": 10, "sh": True})
