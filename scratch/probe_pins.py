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
    print(f"[{time.time()-t0:.1f}s] {label}: {out.decode('utf-8', 'replace').strip()}", flush=True)


# T1: wait 0 gpio 11, then push 10
p1 = [
    pio.wait(0, "gpio", 11),
    pio.set_("x", 10),
    pio.mov("isr", "x"),
    pio.push(),
    pio.jmp(1),
]
run_rx("T1 wait 0 gpio 11", {"i": pio.encode_le(p1)})

# T2: in pins, 32 immediately
p2 = [
    pio.in_("pins", 32),
    pio.push(),
    pio.jmp(0),
]
run_rx("T2 in pins 32 @ t=0", {"i": pio.encode_le(p2)})

# T3: wait 0 gpio 11, then in pins 32
p3 = [
    pio.wait(0, "gpio", 11),
    pio.wait(1, "gpio", 11),
    pio.in_("pins", 32),
    pio.push(),
    pio.jmp(2),
]
run_rx("T3 wait 0, wait 1, in pins 32", {"i": pio.encode_le(p3)})
