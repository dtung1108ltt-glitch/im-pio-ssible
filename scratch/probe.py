import json
import socket


def encode_le(words):
    out = []
    for w in words:
        out.append(w & 0xFF)
        out.append((w >> 8) & 0xFF)
    return out


def probe(obj, timeout=10):
    s = socket.create_connection(("ctf.openpandora.tech", 18166), timeout=10)
    s.settimeout(timeout)
    s.recv(4096)
    s.sendall(b"672\n")
    banner = s.recv(4096)
    print("BANNER:", banner.decode("utf-8", "replace").strip())
    payload = json.dumps(obj)
    s.sendall((payload + "\n").encode())
    out = b""
    try:
        while True:
            c = s.recv(4096)
            if not c:
                break
            out += c
    except socket.timeout:
        print("(timed out)")
    s.close()
    print(payload, "==>", repr(out.decode("utf-8", "replace")))


if __name__ == "__main__":
    # set x, 1; mov isr, x; push block; jmp 0
    prog = encode_le([0xE021, 0xA0C1, 0x8020, 0x0000])
    probe({"i": prog}, timeout=10)
