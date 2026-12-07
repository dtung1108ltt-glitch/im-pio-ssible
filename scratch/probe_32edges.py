import json
import socket
import sys
import time

sys.path.insert(0, r"C:\Users\dtung\.gemini\antigravity-cli\brain\1029a5ba-384d-4411-a30d-d0596e795dff\scratch")
import pio


def run_rx(label, rx_obj):
    t0 = time.time()
    s = socket.create_connection(("ctf.openpandora.tech", 18166), timeout=20)
    s.settimeout(25)
    s.recv(4096)
    s.sendall(b"672\n")
    s.recv(4096)
    s.sendall((json.dumps(rx_obj) + "\n").encode())
    out = b""
    try:
        while True:
            c = s.recv(4096)
            if not c:
                break
            out += c
    except socket.timeout:
        out += b"<TIMEOUT>"
    s.close()
    res = out.decode("utf-8", "replace").strip()
    print(f"[{time.time()-t0:.1f}s] {label}: {res}", flush=True)
    if res.startswith("bad ") and "!=" in res:
        got = int(res.split()[1])
        exp = int(res.split()[-1])
        print(f"    got = 0x{got:08x} = {got:032b}")
        print(f"    exp = 0x{exp:04x}     = {exp:016b}")
        # Find where exp appears inside got
        for shift in range(21):
            if ((got >> shift) & 0xFFF) == exp:
                print(f"    >>> MATCH! (got >> {shift}) & 0xFFF == exp")
            if ((got >> shift) & 0xFFFF) == exp:
                print(f"    >>> EXACT 16-BIT MATCH! (got >> {shift}) & 0xFFFF == exp")
    return res


# E1: 32 rising edges of pin 11 AFTER wait 1 -> wait 0
e1 = [
    pio.wait(1, "gpio", 11),         # 0
    pio.wait(0, "gpio", 11),         # 1
    pio.set_("x", 31),               # 2: 32 bits
    pio.wait(1, "gpio", 11, delay=1),# 3
    pio.in_("pins", 1),              # 4
    pio.wait(0, "gpio", 11),         # 5
    pio.jmp(3, "x--"),               # 6
    pio.push(),                      # 7
    pio.jmp(7),                      # 8
]
run_rx("E1 32 edges after wait1->wait0", {"i": pio.encode_le(e1), "ib": 10, "sh": True})

# E2: 32 rising edges of pin 11 from t=0 (no initial wait 1 -> wait 0)
e2 = [
    pio.set_("x", 31),               # 0: 32 bits
    pio.wait(1, "gpio", 11, delay=1),# 1
    pio.in_("pins", 1),              # 2
    pio.wait(0, "gpio", 11),         # 3
    pio.jmp(1, "x--"),               # 4
    pio.push(),                      # 5
    pio.jmp(5),                      # 6
]
run_rx("E2 32 edges from t=0", {"i": pio.encode_le(e2), "ib": 10, "sh": True})
