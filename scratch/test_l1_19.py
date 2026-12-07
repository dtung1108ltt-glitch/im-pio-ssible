import json
import socket
import sys
import time

sys.path.insert(0, r"C:\Users\dtung\.gemini\antigravity-cli\brain\1029a5ba-384d-4411-a30d-d0596e795dff\scratch")
import pio


def main():
    t0 = time.time()
    s = socket.create_connection(("ctf.openpandora.tech", 18166), timeout=20)
    s.settimeout(25)
    print(s.recv(4096).decode("utf-8", "replace"), end="")
    s.sendall(b"672\n")
    print(s.recv(4096).decode("utf-8", "replace"), end="")

    prog = [
        pio.wait(1, "gpio", 11),         # 0
        pio.wait(0, "gpio", 11),         # 1
        pio.set_("x", 15),               # 2
        pio.wait(1, "gpio", 11, delay=1),# 3
        pio.in_("pins", 1),              # 4
        pio.wait(0, "gpio", 11),         # 5
        pio.jmp(3, "x--"),               # 6
        pio.in_("null", 19),             # 7: shift right 19 instead of 16!
        pio.push(),                      # 8
        pio.jmp(0),                      # 9
    ]
    rx = {"i": pio.encode_le(prog), "ib": 10, "sh": True}
    s.sendall((json.dumps(rx) + "\n").encode())
    resp = s.recv(4096).decode("utf-8", "replace")
    print(f"[{time.time()-t0:.1f}s] RESP:", repr(resp))
    if "level 2:" in resp:
        cfg2 = json.loads(resp.split("level 2: ")[1].strip())
        print("\n--- L2 Disassembly ---")
        print(pio.disasm_json(cfg2))
        print("L2 CFG:", cfg2)
    s.close()


if __name__ == "__main__":
    main()
