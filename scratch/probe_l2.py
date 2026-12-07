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
    s.recv(4096)  # "Team ID: "
    s.sendall(b"672\n")
    f = s.makefile("r", encoding="utf-8", errors="replace")
    l1_line = f.readline()
    assert "level 1:" in l1_line, f"Unexpected: {l1_line}"
    s.sendall((json.dumps(build_l1()) + "\n").encode())
    r1 = f.readline()
    assert "success" in r1, f"L1 failed: {r1}"
    l2_line = f.readline()
    assert "level 2:" in l2_line, f"Unexpected L2: {l2_line}"
    s.sendall((json.dumps(l2_rx) + "\n").encode())
    r2 = f.readline()
    f.close()
    s.close()
    print(f"[{time.time()-t0:.1f}s] {label}: {r2.strip()}", flush=True)
    return r2


# Test 1: Pure handshake test without jmp_pin and without set pindirs
t1 = [
    pio.wait(1, "gpio", 10),
    pio.set_("x", 7),
    pio.mov("isr", "x"),
    pio.push(),
    pio.set_("pins", 0, delay=2),
    pio.jmp(0),
]
test_l2("T1 handshake (set pins, 0, no pindirs)", {"i": pio.encode_le(t1), "seb": 10, "sh": True})

# Test 2: jp=10 WITHOUT set pindirs!
t2 = [
    pio.mov("x", "null", "~"),    # 0
    pio.jmp(3, "pin"),            # 1: if pin 10 == 1 -> done
    pio.jmp(1, "x--"),            # 2: x--, loop (2 cyc/iter)
    pio.mov("isr", "x", "~"),     # 3: isr = ~x
    pio.push(),                   # 4: push
    pio.set_("pins", 0, delay=1), # 5: pull pin 10 low for 2 cyc
    pio.jmp(0),                   # 6: next word
]
test_l2("T2 jp=10 (no pindirs)", {"i": pio.encode_le(t2), "jp": 10, "seb": 10, "sh": True})
