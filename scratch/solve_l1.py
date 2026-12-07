import json
import socket
import sys
import time

sys.path.insert(0, r"C:\Users\dtung\.gemini\antigravity-cli\brain\1029a5ba-384d-4411-a30d-d0596e795dff\scratch")
import pio


def build_l1():
    prog = [
        pio.set_("x", 15),               # 0: 16 bits
        pio.wait(1, "gpio", 11),         # 1: wait for clock high
        pio.wait(0, "gpio", 11),         # 2: wait for clock falling edge (bit k valid on pin 10!)
        pio.in_("pins", 1),              # 3: sample data pin 10
        pio.jmp(1, "x--"),               # 4: loop 16 times
        pio.in_("null", 16),             # 5: shift right 16
        pio.push(),                      # 6: push word
        pio.jmp(0),                      # 7: next word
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


def main():
    t0 = time.time()
    s = socket.create_connection(("ctf.openpandora.tech", 18166), timeout=20)
    s.settimeout(25)
    print(s.recv(4096).decode("utf-8", "replace"), end="")
    s.sendall(b"672\n")
    print(s.recv(4096).decode("utf-8", "replace"), end="")

    rx = build_l1()
    s.sendall((json.dumps(rx) + "\n").encode())
    resp = s.recv(4096).decode("utf-8", "replace")
    print(f"[{time.time()-t0:.1f}s] RESP:", repr(resp))
    if resp.startswith("bad ") and "!=" in resp:
        got = int(resp.split()[1])
        exp = int(resp.split()[-1])
        print(f"    got = 0x{got:08x} = {got:032b}")
        print(f"    exp = 0x{exp:04x}     = {exp:016b}")
    if "level 2:" in resp:
        cfg2 = json.loads(resp.split("level 2: ")[1].strip())
        print("\n--- L2 CFG ---")
        print(cfg2)
        print("\n--- L2 Disassembly ---")
        print(disasm_emu(cfg2))
    s.close()


if __name__ == "__main__":
    main()
