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


# Push [20, 19, 18, 17, 16, 15, 14, 13] IMMEDIATELY (no pin wait!) then halt
p_imm = [
    pio.set_("x", 20),             # 0
    pio.set_("y", 7),              # 1
    pio.mov("isr", "x"),           # 2
    pio.push(),                    # 3
    pio.jmp(5, "x--"),             # 4
    pio.jmp(2, "y--"),             # 5
    pio.jmp(6),                    # 6: HALT
]
test_l2("Push [20..13] IMMEDIATELY (no wait)", {"i": pio.encode_le(p_imm), "sh": True})

# Count how many pulses happen on pin 10 on L2!
# Wait 1 gpio 10, set pins 0, increment counter, wait 10000 cyc? No, just push 1,2,3,4,5,6,7,8,9,10,11,12!
# Actually, push 1, 2, 3, ... on each pulse (start at 1, count up via ~x!)
p_cnt = [
    pio.mov("x", "null", "~"),     # 0: x = 0xffffffff (~x = 0)
    pio.wait(1, "gpio", 10),       # 1
    pio.jmp(3, "x--"),             # 2: ~x becomes 1, 2, 3, ...
    pio.mov("isr", "x", "~"),      # 3
    pio.push(),                    # 4
    pio.set_("pins", 0, delay=1),  # 5
    pio.jmp(1),                    # 6
]
test_l2("Count pulses on L2 (1,2,3,...)", {"i": pio.encode_le(p_cnt), "seb": 10, "sh": True})
