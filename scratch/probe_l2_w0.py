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


# Test 1: Push 13 for Word 0 (after waiting for pin 10 == 1 and handshaking!),
# then measure Words 1..7 with our exact 9-cycle pre-loop!
# If Words 1..7 ALL PASS, server MUST print `bad 13 != <exp0>`!!
p1 = [
    pio.wait(1, "gpio", 10),              # 0: wait for Word 0 done
    pio.set_("y", 13),                    # 1
    pio.mov("isr", "y"),                  # 2
    pio.push(),                           # 3: push 13 as Word 0
    pio.set_("pins", 0, delay=1),         # 4: handshake Word 0
    # Loop for Words 1..7:
    pio.mov("x", "null", "~", delay=7),   # 5: 8 cyc
    pio.mov("y", "y"),                    # 6: +1 = 9 cyc
    pio.jmp(9, "pin"),                    # 7
    pio.jmp(7, "x--"),                    # 8
    pio.mov("isr", "x", "~"),             # 9
    pio.push(),                           # 10
    pio.set_("pins", 0, delay=1),         # 11
    pio.jmp(5),                           # 12
]
test_l2("T1 Word0=13, Words 1..7 measured (9 cyc)", {"i": pio.encode_le(p1), "j": 10, "seb": 10, "sh": True})

# Test 2: Wait for ANY pin != 0 at t=0 on Level 2, save in Y, push Y 8 times!
p2 = [
    pio.mov("x", "pins"),   # 0
    pio.jmp(0, "!x"),       # 1
    pio.mov("y", "x"),      # 2
    pio.set_("x", 7),       # 3
    pio.mov("isr", "y"),    # 4
    pio.push(),             # 5
    pio.jmp(4, "x--"),      # 6
    pio.jmp(7),             # 7: HALT
]
test_l2("T2 first non-zero GPIO mask on L2", {"i": pio.encode_le(p2), "sh": True})
