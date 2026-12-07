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
        if exp != 0 and got % exp == 0:
            print(f"    RATIO got/exp = {got // exp}")
    return res


# Test A again
prog_a = [
    pio.wait(1, "gpio", 11),         # 0
    pio.wait(0, "gpio", 11),         # 1
    pio.set_("x", 15),               # 2
    pio.wait(1, "gpio", 11, delay=1),# 3
    pio.in_("pins", 1),              # 4
    pio.wait(0, "gpio", 11),         # 5
    pio.jmp(3, "x--"),               # 6
    pio.in_("null", 16),             # 7
    pio.push(),                      # 8
    pio.jmp(0),                      # 9
]
run_rx("Test A repeat", {"i": pio.encode_le(prog_a), "ib": 10, "sh": True})

# Test C: Sample pin 11 every 8 cycles (28 samples = 224 cycles) after wait 1 -> wait 0
prog_c = (
    [pio.wait(1, "gpio", 11), pio.wait(0, "gpio", 11)]
    + [pio.in_("pins", 1, delay=7) for _ in range(27)]
    + [pio.in_("null", 5), pio.push(), pio.jmp(30)]
)
run_rx("Test C (27 samples of p11 every 8 cycles)", {"i": pio.encode_le(prog_c), "ib": 11, "sh": True})
