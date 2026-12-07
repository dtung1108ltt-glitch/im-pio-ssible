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
        print(f"    got = 0x{got:08x}")
        # Unpack 16 samples of 2 bits (pin11 = bit0, pin12 = bit1), earliest sample in lowest bits (since shift right)
        p11 = "".join(str((got >> (2 * k)) & 1) for k in range(16))
        p12 = "".join(str((got >> (2 * k + 1)) & 1) for k in range(16))
        print(f"    t  : 0123456789abcdef")
        print(f"    p11: {p11}")
        print(f"    p12: {p12}")
    return res


# Capture 16 cycles of (pin 11, pin 12) starting at wait 1 gpio 11
# Remember: push Y 8 times then halt!
c1 = (
    [pio.wait(1, "gpio", 11)]
    + [pio.in_("pins", 2) for _ in range(16)]
    + [
        pio.mov("y", "isr"),
        pio.set_("x", 7),
        pio.mov("isr", "y"),
        pio.push(),
        pio.jmp(19, "x--"),
        pio.jmp(22),
    ]
)
run_rx("C1 16 cyc of (p11,p12) from wait 1 gpio 11", {"i": pio.encode_le(c1), "ib": 11, "sh": True})

# Capture 16 cycles of (pin 11, pin 12) starting at wait 1 gpio 12 -> wait 0 gpio 12
c2 = (
    [pio.wait(1, "gpio", 12), pio.wait(0, "gpio", 12)]
    + [pio.in_("pins", 2) for _ in range(16)]
    + [
        pio.mov("y", "isr"),
        pio.set_("x", 7),
        pio.mov("isr", "y"),
        pio.push(),
        pio.jmp(20, "x--"),
        pio.jmp(23),
    ]
)
run_rx("C2 16 cyc of (p11,p12) from wait 1->0 gpio 12", {"i": pio.encode_le(c2), "ib": 11, "sh": True})
