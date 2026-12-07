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


# Test 1: Measure & push ONLY Word 0 (9 cyc pre-loop), then push 1 seven times and HALT!
p1 = [
    pio.mov("x", "null", "~", delay=7),   # 0: 8 cyc
    pio.mov("y", "y"),                    # 1: +1 = 9 cyc
    pio.jmp(4, "pin"),                    # 2
    pio.jmp(2, "x--"),                    # 3
    pio.mov("isr", "x", "~"),             # 4
    pio.push(),                           # 5: push Word 0
    pio.set_("x", 6),                     # 6: push `1` 7 times
    pio.set_("y", 1),                     # 7
    pio.mov("isr", "y"),                  # 8
    pio.push(),                           # 9
    pio.jmp(8, "x--"),                    # 10
    pio.jmp(11),                          # 11: HALT
]
test_l2("P1 Word 0 only (then 1s)", {"i": pio.encode_le(p1), "j": 10, "seb": 10, "sh": True})

# Test 2: Measure & push Word 0 AND Word 1 (9 cyc pre-loop), then push 1 six times and HALT!
p2 = [
    # Word 0
    pio.mov("x", "null", "~", delay=7),   # 0
    pio.mov("y", "y"),                    # 1
    pio.jmp(4, "pin"),                    # 2
    pio.jmp(2, "x--"),                    # 3
    pio.mov("isr", "x", "~"),             # 4
    pio.push(),                           # 5: push Word 0
    pio.set_("pins", 0, delay=1),         # 6: handshake
    # Word 1
    pio.mov("x", "null", "~", delay=7),   # 7
    pio.mov("y", "y"),                    # 8
    pio.jmp(11, "pin"),                   # 9
    pio.jmp(9, "x--"),                    # 10
    pio.mov("isr", "x", "~"),             # 11
    pio.push(),                           # 12: push Word 1
    # Push 1 six times, halt
    pio.set_("x", 5),                     # 13
    pio.set_("y", 1),                     # 14
    pio.mov("isr", "y"),                  # 15
    pio.push(),                           # 16
    pio.jmp(15, "x--"),                   # 17
    pio.jmp(18),                          # 18: HALT
]
test_l2("P2 Word 0 + Word 1 (then 1s)", {"i": pio.encode_le(p2), "j": 10, "seb": 10, "sh": True})
