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


def build_l2(init_delay=1, loop_delay=7):
    prog = [
        pio.mov("y", "y", delay=init_delay),         # 0: startup alignment
        pio.mov("x", "null", "~", delay=loop_delay), # 1: x = 0xffffffff
        pio.mov("y", "y"),                           # 2: +1 cyc
        pio.jmp(5, "pin"),                           # 3: if pin 10 == 1 -> done
        pio.jmp(3, "x--"),                           # 4: 2 cyc/iter
        pio.pull(0, 0),                              # 5: pull a_k = e[2k]
        pio.mov("isr", "osr"),                       # 6
        pio.push(),                                  # 7: push e[2k]
        pio.pull(0, 0),                              # 8: discard ~(a_k - b_k)
        pio.mov("isr", "x", "~"),                    # 9: isr = b_k = e[2k+1]
        pio.push(),                                  # 10: push e[2k+1]
        pio.set_("pins", 0, delay=1),                # 11: handshake pin 10 low
        pio.jmp(1),                                  # 12: loop
    ]
    return {"i": pio.encode_le(prog), "j": 10, "seb": 10, "sh": True}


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


def main():
    t0 = time.time()
    s = socket.create_connection(("ctf.openpandora.tech", 18166), timeout=20)
    s.settimeout(30)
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
    print(f"[{time.time()-t0:.1f}s] L2 RESP: {r2.strip()}")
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


if __name__ == "__main__":
    main()
