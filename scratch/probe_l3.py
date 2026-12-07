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


def build_l2():
    prog = [
        pio.mov("y", "y", delay=1),
        pio.mov("x", "null", "~", delay=7),
        pio.mov("y", "y"),
        pio.jmp(5, "pin"),
        pio.jmp(3, "x--"),
        pio.pull(0, 0),
        pio.pull(0, 0),
        pio.mov("isr", "osr"),
        pio.push(),
        pio.mov("isr", "x", "~"),
        pio.push(),
        pio.set_("pins", 0, delay=1),
        pio.jmp(1),
    ]
    return {"i": pio.encode_le(prog), "j": 10, "seb": 10, "sh": True}


def test_l3(label, l3_rx):
    t0 = time.time()
    s = socket.create_connection(("ctf.openpandora.tech", 18166), timeout=20)
    s.settimeout(35)
    s.recv(4096)
    s.sendall(b"672\n")
    f = s.makefile("r", encoding="utf-8", errors="replace")
    f.readline()  # level 1
    s.sendall((json.dumps(build_l1()) + "\n").encode())
    r1 = f.readline()
    assert "success" in r1, f"L1 failed: {r1}"
    f.readline()  # level 2
    s.sendall((json.dumps(build_l2()) + "\n").encode())
    r2 = f.readline()
    assert "success" in r2, f"L2 failed: {r2}"
    f.readline()  # level 3
    s.sendall((json.dumps(l3_rx) + "\n").encode())
    r3 = f.readline()
    extra = ""
    if "success" in r3 or "{" in r3:
        try:
            extra = f.readline()
        except Exception:
            pass
    f.close()
    s.close()
    print(f"[{time.time()-t0:.1f}s] {label}: {r3.strip()} {extra.strip()}", flush=True)
    return r3


# Test 1: Simple pass-through pull block -> push (no sh)
p1 = [
    pio.pull(0, 1),
    pio.mov("isr", "osr"),
    pio.push(),
    pio.jmp(0),
]
r = test_l3("T1 pull block (no sh)", {"i": pio.encode_le(p1)})

# Test 2: Measure 4-cycle poll count (~x) and pack ((~x) << 16) | (V & 0xFFFF)
# Wait: with isd=right (default): in osr, 16; in x, 16 -> puts osr[15:0] in low 16 bits, x[15:0] in high 16 bits!
p2 = [
    pio.mov("x", "null", "~"),   # 0: x = 0xffffffff
    pio.pull(0, 0),              # 1: poll loop (4 cyc/iter)
    pio.mov("y", "osr"),         # 2
    pio.jmp(5, "x!=y"),          # 3: got word!
    pio.jmp(1, "x--"),           # 4: decrement x, loop
    pio.mov("x", "x", "~"),      # 5: x = poll iterations (~x)
    pio.mov("isr", "null"),      # 6
    pio.in_("osr", 16),          # 7: low 16 = masked_V
    pio.in_("x", 16),            # 8: high 16 = poll_count
    pio.push(),                  # 9
    pio.jmp(0),                  # 10
]
res2 = test_l3("T2 4-cyc poll count + masked_V", {"i": pio.encode_le(p2)})
if "!=" in res2:
    got = int(res2.split()[1])
    exp = int(res2.split()[-1])
    print(f"    poll_count = {got >> 16}, masked_V = {got & 0xFFFF} (0x{got&0xFFFF:x}), exp = {exp} (0x{exp:x}), exp&3 = {exp&3}, diff_mask = {exp - (got & 0xFFFF)}")
