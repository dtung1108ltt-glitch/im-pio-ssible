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


# W1: 32 cycles of pin 11 starting at t=0 (1 sample every 2 cycles because of jmp loop, OR unrolled!)
# Better: unroll 16x `in pins, 2` so it's 1 sample PER CYCLE (no loop overhead)!
# Start at wait 0 gpio 11, then 16x `in pins, 2` (ib=10) -> 16 cycles of (pin10, pin11)
w1 = [pio.wait(0, "gpio", 11)] + [pio.in_("pins", 2) for _ in range(16)] + [pio.push(), pio.jmp(17)]
run_rx("W1 16 cycles of (p10,p11) from wait 0 gpio 11", {"i": pio.encode_le(w1), "ib": 10, "sh": True})

# W2: 28 cycles of pin 11 (unrolled `in pins, 1` with ib=11) starting from wait 0 gpio 11, then `in null, 4`
w2 = [pio.wait(0, "gpio", 11)] + [pio.in_("pins", 1) for _ in range(28)] + [pio.in_("null", 4), pio.push(), pio.jmp(30)]
run_rx("W2 28 cycles of p11 from wait 0 gpio 11", {"i": pio.encode_le(w2), "ib": 11, "sh": True})

# W3: 28 cycles of pin 11 starting from t=0 (to see startup timing!)
w3 = [pio.in_("pins", 1) for _ in range(28)] + [pio.in_("null", 4), pio.push(), pio.jmp(29)]
run_rx("W3 28 cycles of p11 from t=0", {"i": pio.encode_le(w3), "ib": 11, "sh": True})
