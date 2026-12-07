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


def build_l2():
    prog = [
        pio.mov("y", "y", delay=1),
        pio.mov("x", "null", "~", delay=7),
        pio.mov("y", "y"),
        pio.jmp(5, "pin"),
        pio.jmp(3, "x--"),
        pio.pull(0, 0),
        pio.pull(0, 0),
        pio.mov("isr", "osr"),
        pio.push(),
        pio.mov("isr", "x", "~"),
        pio.push(),
        pio.set_("pins", 0, delay=1),
        pio.jmp(1),
    ]
    return {"i": pio.encode_le(prog), "j": 10, "seb": 10, "sh": True}


def build_l3(init_delay=14, push_delay=13):
    prog = [
        pio.mov("y", "y", delay=init_delay),  # 0: t=0..14 (15 cyc)
        pio.mov("x", "null", "~"),            # 1: t=15 (1 cyc), x=0xffffffff
        pio.pull(0, 0),                       # 2: t=16 (m=0), 22 (m=1), 28 (m=2), 34 (m=3)
        pio.mov("y", "osr"),                  # 3: +1 cyc
        pio.jmp(6, "x!=y"),                   # 4: +2 cyc -> got word!
        pio.jmp(2, "x--", delay=2),           # 5: +3..+5 cyc (total 6 cyc/iter!)
        pio.out("null", 2),                   # 6: +3 cyc: discard bottom 2 bits of OSR
        pio.mov("x", "x", "~"),               # 7: +4 cyc: x = m (= V & 3)
        pio.mov("isr", "null"),               # 8: +5 cyc: clear ISR
        pio.in_("x", 2),                      # 9: +6 cyc: ISR[31:30] = b_k
        pio.in_("osr", 30),                   # 10: +7 cyc: ISR = ((V>>2)<<2) | b_k == V
        pio.push(0, 1, delay=push_delay),     # 11: +8..+21 cyc (14 cyc)
        pio.jmp(1),                           # 12: +22 cyc -> `1: mov x, ~null` (+23) -> `2: pull` (+24!)
    ]
    return {"i": pio.encode_le(prog), "isd": True, "osd": True}


def run_once(init_delay=14, push_delay=13):
    t0 = time.time()
    s = socket.create_connection(("ctf.openpandora.tech", 18166), timeout=20)
    s.settimeout(35)
    s.recv(4096)
    s.sendall(b"672\n")
    f = s.makefile("r", encoding="utf-8", errors="replace")
    f.readline()  # level 1
    s.sendall((json.dumps(build_l1()) + "\n").encode())
    r1 = f.readline()
    assert "success" in r1, f"L1 failed: {r1}"
    f.readline()  # level 2
    s.sendall((json.dumps(build_l2()) + "\n").encode())
    r2 = f.readline()
    assert "success" in r2, f"L2 failed: {r2}"
    f.readline()  # level 3
    s.sendall((json.dumps(build_l3(init_delay, push_delay)) + "\n").encode())
    out = ""
    while True:
        line = f.readline()
        if not line:
            break
        out += line
        print(f"[{time.time()-t0:.1f}s] >> {line.strip()}", flush=True)
    f.close()
    s.close()
    return out


if __name__ == "__main__":
    for attempt in range(3):
        print(f"=== Attempt {attempt + 1} ===", flush=True)
        out = run_once(14, 13)
        if "success" in out or "{" in out or "flag" in out.lower():
            break
