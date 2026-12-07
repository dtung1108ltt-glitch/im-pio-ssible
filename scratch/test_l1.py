import json
import socket
import sys

sys.path.insert(0, r"C:\Users\dtung\.gemini\antigravity-cli\brain\1029a5ba-384d-4411-a30d-d0596e795dff\scratch")
import pio


def build_l1():
    # Data pin = 10 (in_base=10), Clock pin = 11
    prog = [
        pio.wait(0, "gpio", 11),         # 0: wait for low (start of set x, 15 side 0 [7])
        pio.set_("x", 15),               # 1: 16 bits
        pio.wait(1, "gpio", 11, delay=1),# 2: wait for clock rising edge + 1 cycle
        pio.in_("pins", 1),              # 3: sample data pin 10
        pio.wait(0, "gpio", 11),         # 4: wait for clock low
        pio.jmp(2, "x--"),               # 5: loop 16 times
        pio.in_("null", 16),             # 6: shift right 16 (assuming IN_SHIFTDIR=right)
        pio.push(),                      # 7: push to RX FIFO
        pio.wait(1, "gpio", 11),         # 8: wait for pull block high
        pio.jmp(0),                      # 9: back to word loop
    ]
    return {"i": pio.encode_le(prog), "ib": 10}


def main():
    s = socket.create_connection(("ctf.openpandora.tech", 18166), timeout=10)
    s.settimeout(10)
    print(s.recv(4096).decode("utf-8", "replace"), end="")
    s.sendall(b"672\n")
    l1_line = s.recv(4096).decode("utf-8", "replace")
    print(l1_line, end="")
    cfg = json.loads(l1_line.split("level 1: ")[1].strip())
    print("\n--- L1 Disassembly ---")
    print(pio.disasm_json(cfg))
    print("----------------------")

    rx = build_l1()
    print("Sending:", json.dumps(rx))
    s.sendall((json.dumps(rx) + "\n").encode())
    resp = s.recv(4096).decode("utf-8", "replace")
    print("RESP:", repr(resp))
    if "level 2:" in resp:
        cfg2 = json.loads(resp.split("level 2: ")[1].strip())
        print("\n--- L2 Disassembly ---")
        print(pio.disasm_json(cfg2))
        print("L2 CFG:", cfg2)
    s.close()


if __name__ == "__main__":
    main()
