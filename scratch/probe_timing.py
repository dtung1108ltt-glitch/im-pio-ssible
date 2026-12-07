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
    return res


# Probe 1: Check if Word 0 passes with in null, 19 (push 1 for Word 1+)
p1 = [
    pio.wait(1, "gpio", 11),         # 0
    pio.wait(0, "gpio", 11),         # 1
    pio.set_("x", 15),               # 2
    pio.wait(1, "gpio", 11, delay=1),# 3
    pio.in_("pins", 1),              # 4
    pio.wait(0, "gpio", 11),         # 5
    pio.jmp(3, "x--"),               # 6
    pio.in_("null", 19),             # 7
    pio.push(),                      # 8: push word 0
    pio.set_("x", 1),                # 9
    pio.mov("isr", "x"),             # 10
    pio.push(),                      # 11
    pio.jmp(10),                     # 12
]
run_rx("P1 check Word 0 with in null,19", {"i": pio.encode_le(p1), "ib": 10, "sh": True})

# Probe 2: Measure duration of first LOW pulse on pin 11 (in 5-cycle units)
p2 = [
    pio.wait(1, "gpio", 11),   # 0
    pio.wait(0, "gpio", 11),   # 1
    pio.mov("x", "null", "~"), # 2: x = 0xffffffff
    pio.mov("isr", "null"),    # 3: loop
    pio.in_("pins", 1),        # 4: read pin 11
    pio.mov("y", "isr"),       # 5
    pio.jmp(8, "!y"),          # 6: if pin 11 == 0, continue
    pio.jmp(9),                # 7: pin 11 == 1, exit
    pio.jmp(3, "x--"),         # 8: x--, loop (5 cycles/iter)
    pio.mov("isr", "x", "~"),  # 9: ~x = iterations
    pio.push(),                # 10
    pio.jmp(9),                # 11
]
run_rx("P2 first LOW duration (x5 cyc)", {"i": pio.encode_le(p2), "ib": 11, "sh": True})

# Probe 3: Measure duration of HIGH pulse right after first LOW pulse (in 5-cycle units)
p3 = [
    pio.wait(1, "gpio", 11),   # 0
    pio.wait(0, "gpio", 11),   # 1
    pio.wait(1, "gpio", 11),   # 2
    pio.mov("x", "null", "~"), # 3: x = 0xffffffff
    pio.mov("isr", "null"),    # 4: loop
    pio.in_("pins", 1),        # 5: read pin 11
    pio.mov("y", "isr"),       # 6
    pio.jmp(9, "!y"),          # 7: if pin 11 == 0, exit!
    pio.jmp(4, "x--"),         # 8: x--, loop (5 cycles/iter)
    pio.mov("isr", "x", "~"),  # 9: ~x = iterations
    pio.push(),                # 10
    pio.jmp(9),                # 11
]
run_rx("P3 next HIGH duration (x5 cyc)", {"i": pio.encode_le(p3), "ib": 11, "sh": True})
