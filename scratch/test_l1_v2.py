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
    return res


# Test A: L1 receiver starting with wait 1 gpio 11 (to wait for TX startup)!
prog_a = [
    pio.wait(1, "gpio", 11),         # 0: wait for TX pull block side 1 [7] (initial high!)
    pio.wait(0, "gpio", 11),         # 1: wait for set x, 15 side 0 [7] (start low!)
    pio.set_("x", 15),               # 2: 16 bits
    pio.wait(1, "gpio", 11, delay=1),# 3: wait for clock rising edge + 1 cycle
    pio.in_("pins", 1),              # 4: sample data pin 10
    pio.wait(0, "gpio", 11),         # 5: wait for clock low
    pio.jmp(3, "x--"),               # 6: loop 16 times
    pio.in_("null", 16),             # 7: shift right 16
    pio.push(),                      # 8: push to RX FIFO
    pio.jmp(0),                      # 9: back to wait 1 gpio 11 (next word's pull block high!)
]
res = run_rx("Test A (wait 1 first, ib=10, sh=True)", {"i": pio.encode_le(prog_a), "ib": 10, "sh": True})

if "level 2:" not in res:
    # Test B: Capture 28 cycles of pin 11 starting from first falling edge (wait 1 then wait 0)
    prog_b = (
        [pio.wait(1, "gpio", 11), pio.wait(0, "gpio", 11)]
        + [pio.in_("pins", 1) for _ in range(27)]
        + [pio.in_("null", 5), pio.push(), pio.jmp(30)]
    )
    run_rx("Test B (27 cycles of p11 from 1->0)", {"i": pio.encode_le(prog_b), "ib": 11, "sh": True})
