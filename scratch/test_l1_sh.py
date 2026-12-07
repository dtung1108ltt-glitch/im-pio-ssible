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


# Our L1 receiver WITH sh: True!
prog = [
    pio.wait(0, "gpio", 11),         # 0: wait for low (start of set x, 15 side 0 [7])
    pio.set_("x", 15),               # 1: 16 bits
    pio.wait(1, "gpio", 11, delay=1),# 2: wait for clock rising edge + 1 cycle
    pio.in_("pins", 1),              # 3: sample data pin 10
    pio.wait(0, "gpio", 11),         # 4: wait for clock low
    pio.jmp(2, "x--"),               # 5: loop 16 times
    pio.in_("null", 16),             # 6: shift right 16
    pio.push(),                      # 7: push to RX FIFO
    pio.wait(1, "gpio", 11),         # 8: wait for pull block high
    pio.jmp(0),                      # 9: back to word loop
]
run_rx("L1 with sh=True, ib=10", {"i": pio.encode_le(prog), "ib": 10, "sh": True})
