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


def disasm_emu(cfg):
    words = pio.decode_le(cfg["i"])
    sc = cfg.get("sc", 0)
    se = cfg.get("se", False)
    lines = []
    for idx, w in enumerate(words):
        ds = (w >> 8) & 31
        total_side = sc + (1 if se else 0)
        delay_bits = 5 - total_side
        delay = ds & ((1 << delay_bits) - 1)
        side_info = ""
        if se:
            en = (ds >> 4) & 1
            if en:
                sv = (ds >> delay_bits) & ((1 << sc) - 1)
                side_info = f" side {sv:0{sc}b}"
        elif sc > 0:
            sv = (ds >> delay_bits) & ((1 << sc) - 1)
            side_info = f" side {sv:0{sc}b}"
        base = pio.disasm_one(w, sc=0, se=False).split(" [")[0]
        dstr = f" [{delay}]" if delay else ""
        lines.append(f"{idx:2d}: 0x{w:04x}  {base}{side_info}{dstr}")
    return "\n".join(lines)


def test_l2(label, l2_rx):
    t0 = time.time()
    s = socket.create_connection(("ctf.openpandora.tech", 18166), timeout=20)
    s.settimeout(30)
    s.recv(4096)
    s.sendall(b"672\n")
    f = s.makefile("r", encoding="utf-8", errors="replace")
    f.readline()
    s.sendall((json.dumps(build_l1()) + "\n").encode())
    r1 = f.readline()
    assert "success" in r1, f"L1 failed: {r1}"
    f.readline()
    s.sendall((json.dumps(l2_rx) + "\n").encode())
    r2 = f.readline()
    print(f"[{time.time()-t0:.1f}s] {label}: {r2.strip()}", flush=True)
    if "success" in r2:
        l3_line = f.readline()
        print("L3 RAW:", l3_line.strip())
        if "level 3:" in l3_line:
            cfg3 = json.loads(l3_line.split("level 3: ")[1].strip())
            print("\n--- L3 CFG ---")
            print(cfg3)
            print("\n--- L3 Disassembly ---")
            print(disasm_emu(cfg3))
    f.close()
    s.close()
    return r2


# Option 1: push [pull_2, b_k]
p_opt1 = [
    pio.mov("y", "y", delay=1),          # 0
    pio.mov("x", "null", "~", delay=7),  # 1
    pio.mov("y", "y"),                   # 2
    pio.jmp(5, "pin"),                   # 3
    pio.jmp(3, "x--"),                   # 4
    pio.pull(0, 0),                      # 5: discard pull_1 (~a_k)
    pio.pull(0, 0),                      # 6: pull_2 (= a_k + b_k)
    pio.mov("isr", "osr"),               # 7
    pio.push(),                          # 8: push pull_2
    pio.mov("isr", "x", "~"),            # 9: b_k
    pio.push(),                          # 10: push b_k
    pio.set_("pins", 0, delay=1),        # 11
    pio.jmp(1),                          # 12
]
r = test_l2("Opt1 [pull_2, b_k]", {"i": pio.encode_le(p_opt1), "j": 10, "seb": 10, "sh": True})

if "success" not in r:
    # Option 2: push [~pull_1, b_k]
    p_opt2 = [
        pio.mov("y", "y", delay=1),          # 0
        pio.mov("x", "null", "~", delay=7),  # 1
        pio.mov("y", "y"),                   # 2
        pio.jmp(5, "pin"),                   # 3
        pio.jmp(3, "x--"),                   # 4
        pio.pull(0, 0),                      # 5: pull_1 (~a_k)
        pio.mov("isr", "osr", "~"),          # 6: ~pull_1 (= a_k!)
        pio.push(),                          # 7: push a_k
        pio.pull(0, 0),                      # 8: discard pull_2
        pio.mov("isr", "x", "~"),            # 9: b_k
        pio.push(),                          # 10: push b_k
        pio.set_("pins", 0, delay=1),        # 11
        pio.jmp(1),                          # 12
    ]
    test_l2("Opt2 [~pull_1, b_k]", {"i": pio.encode_le(p_opt2), "j": 10, "seb": 10, "sh": True})
