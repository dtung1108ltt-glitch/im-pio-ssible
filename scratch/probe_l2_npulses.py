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


for n_pulses in [5, 8]:
    prog = [
        pio.set_("y", n_pulses - 1),   # 0: wait for n_pulses pulses
        pio.wait(1, "gpio", 10),       # 1
        pio.set_("pins", 0, delay=1),  # 2
        pio.jmp(1, "y--"),             # 3
        # If we reached here, n_pulses occurred! Push 25 eight times!
        pio.set_("x", 25),             # 4
        pio.set_("y", 7),              # 5
        pio.mov("isr", "x"),           # 6
        pio.push(),                    # 7
        pio.jmp(6, "y--"),             # 8
        pio.jmp(9),                    # 9: HALT
    ]
    test_l2(f"Wait for {n_pulses} pulses then push 25", {"i": pio.encode_le(prog), "seb": 10, "sh": True})
