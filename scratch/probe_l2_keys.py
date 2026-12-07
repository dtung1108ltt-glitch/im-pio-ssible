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
    f.readline()  # level 2: ...
    s.sendall((json.dumps(l2_rx) + "\n").encode())
    r2 = f.readline()
    f.close()
    s.close()
    print(f"[{time.time()-t0:.1f}s] {label}: {r2.strip()}", flush=True)
    return r2


# Test A: 5-cycle loop without jmp_pin (guaranteed to work!)
pa = [
    pio.mov("x", "null", "~"),    # 0: x = 0xffffffff
    pio.mov("isr", "null"),       # 1: loop
    pio.in_("pins", 1),           # 2: read pin 10
    pio.mov("y", "isr"),          # 3
    pio.jmp(6, "!y"),             # 4: if pin 10 == 0 -> continue
    pio.jmp(7),                   # 5: pin 10 == 1 -> done!
    pio.jmp(1, "x--"),            # 6: 5 cycles/iter!
    pio.mov("isr", "x", "~"),     # 7: ~x
    pio.push(),                   # 8
    pio.set_("pins", 0, delay=1), # 9: handshake pin 10 low
    pio.jmp(0),                   # 10
]
test_l2("TA 5-cyc loop (ib=10)", {"i": pio.encode_le(pa), "ib": 10, "seb": 10, "sh": True})

# Test B: 2-cycle loop trying "j": 10 and "jb": 10 and "jmp": 10
pb = [
    pio.mov("x", "null", "~"),    # 0
    pio.jmp(3, "pin"),            # 1: if pin == 1 -> done
    pio.jmp(1, "x--"),            # 2: 2 cyc/iter
    pio.mov("isr", "x", "~"),     # 3
    pio.push(),                   # 4
    pio.set_("pins", 0, delay=1), # 5
    pio.jmp(0),                   # 6
]
for k in ["j", "jb", "jmp"]:
    res = test_l2(f"TB 2-cyc loop ({k}=10)", {"i": pio.encode_le(pb), k: 10, "seb": 10, "sh": True})
    if "!=" in res:
        print(f">>> FOUND jmp_pin KEY: {k!r}!!")
        break
