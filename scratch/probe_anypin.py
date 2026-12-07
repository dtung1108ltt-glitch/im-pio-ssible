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


# P1: Loop until ANY pin (0..31) is non-zero, then push that 32-bit mask!
p1 = [
    pio.mov("x", "pins"),   # 0: x = pins (32 bits)
    pio.jmp(0, "!x"),       # 1: if x == 0, loop
    pio.mov("isr", "x"),    # 2: isr = x
    pio.push(),             # 3: push
    pio.jmp(2),             # 4: repeat
]
run_rx("P1 wait for ANY pin != 0", {"i": pio.encode_le(p1)})

# P2: Same as P1, but ALSO pass "sh": true (just in case!)
run_rx("P2 wait for ANY pin != 0 (sh=true)", {"i": pio.encode_le(p1), "sh": True})

# P3: What if we don't wait on pins, just count 1000 cycles, then read pins?
p3 = [
    pio.set_("x", 31, delay=31), # 0
    pio.jmp(1, "x--", delay=31), # 1: ~1024 cycles
    pio.mov("x", "pins"),        # 2
    pio.mov("isr", "x"),         # 3
    pio.push(),                  # 4
    pio.jmp(3),                  # 5
]
run_rx("P3 read pins after ~1024 cycles", {"i": pio.encode_le(p3)})
