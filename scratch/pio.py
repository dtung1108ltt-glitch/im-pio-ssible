"""RP2040 PIO assembler & disassembler helper."""


def encode_le(words):
    out = []
    for w in words:
        out.append(w & 0xFF)
        out.append((w >> 8) & 0xFF)
    return out


def decode_le(byte_list):
    return [byte_list[i] | (byte_list[i + 1] << 8) for i in range(0, len(byte_list), 2)]


def disasm_one(w, sc=0, se=False):
    op = (w >> 13) & 7
    ds = (w >> 8) & 31
    side_str = ""
    if se:
        en = (ds >> 4) & 1
        side_bits = sc - 1
        delay_bits = 5 - sc
        delay = ds & ((1 << delay_bits) - 1)
        if en:
            side_val = (ds >> delay_bits) & ((1 << side_bits) - 1)
            side_str = f" side {side_val}"
    elif sc > 0:
        side_bits = sc
        delay_bits = 5 - sc
        delay = ds & ((1 << delay_bits) - 1)
        side_val = (ds >> delay_bits) & ((1 << side_bits) - 1)
        side_str = f" side {side_val}"
    else:
        delay = ds
    delay_str = f" [{delay}]" if delay else ""

    if op == 0:  # JMP
        conds = ["", "!x, ", "x--, ", "!y, ", "y--, ", "x!=y, ", "pin, ", "!osre, "]
        cond = (w >> 5) & 7
        addr = w & 31
        mnem = f"jmp {conds[cond]}{addr}"
    elif op == 1:  # WAIT
        pol = (w >> 7) & 1
        src = (w >> 5) & 3
        idx = w & 31
        srcs = ["gpio", "pin", "irq", "res3"]
        mnem = f"wait {pol} {srcs[src]} {idx}"
    elif op == 2:  # IN
        src = (w >> 5) & 7
        cnt = w & 31
        if cnt == 0:
            cnt = 32
        srcs = ["pins", "x", "y", "null", "res4", "res5", "isr", "osr"]
        mnem = f"in {srcs[src]}, {cnt}"
    elif op == 3:  # OUT
        dst = (w >> 5) & 7
        cnt = w & 31
        if cnt == 0:
            cnt = 32
        dsts = ["pins", "x", "y", "null", "pindirs", "pc", "isr", "exec"]
        mnem = f"out {dsts[dst]}, {cnt}"
    elif op == 4:  # PUSH / PULL
        is_pull = (w >> 7) & 1
        iff = (w >> 6) & 1
        blk = (w >> 5) & 1
        if is_pull:
            parts = ["pull"]
            if iff:
                parts.append("ifempty")
            parts.append("block" if blk else "noblock")
        else:
            parts = ["push"]
            if iff:
                parts.append("iffull")
            parts.append("block" if blk else "noblock")
        mnem = " ".join(parts)
    elif op == 5:  # MOV
        dst = (w >> 5) & 7
        mop = (w >> 3) & 3
        src = w & 7
        dsts = ["pins", "x", "y", "res3", "exec", "pc", "isr", "osr"]
        srcs = ["pins", "x", "y", "null", "res4", "status", "isr", "osr"]
        mops = ["", "~", "::", "res3"]
        mnem = f"mov {dsts[dst]}, {mops[mop]}{srcs[src]}"
    elif op == 6:  # IRQ
        clr = (w >> 6) & 1
        wt = (w >> 5) & 1
        idx = w & 31
        rel = " rel" if (idx & 16) else ""
        idx_num = idx & 15
        if clr:
            mnem = f"irq clear {idx_num}{rel}"
        elif wt:
            mnem = f"irq wait {idx_num}{rel}"
        else:
            mnem = f"irq set {idx_num}{rel}"
    elif op == 7:  # SET
        dst = (w >> 5) & 7
        data = w & 31
        dsts = ["pins", "x", "y", "res3", "pindirs", "res5", "res6", "res7"]
        mnem = f"set {dsts[dst]}, {data}"
    return f"{mnem}{side_str}{delay_str}"


def disasm_json(cfg):
    words = decode_le(cfg["i"])
    sc = cfg.get("sc", 0)
    se = cfg.get("se", False)
    lines = []
    for idx, w in enumerate(words):
        lines.append(f"{idx:2d}: 0x{w:04x}  {disasm_one(w, sc=sc, se=se)}")
    return "\n".join(lines)


# Simple assembler primitives (no sideset, optional delay 0..31)
def jmp(addr, cond="", delay=0):
    conds = {"": 0, "!x": 1, "x--": 2, "!y": 3, "y--": 4, "x!=y": 5, "pin": 6, "!osre": 7}
    return (0 << 13) | ((delay & 31) << 8) | (conds[cond] << 5) | (addr & 31)


def wait(pol, src, idx, delay=0):
    srcs = {"gpio": 0, "pin": 1, "irq": 2}
    return (1 << 13) | ((delay & 31) << 8) | ((pol & 1) << 7) | (srcs[src] << 5) | (idx & 31)


def in_(src, cnt, delay=0):
    srcs = {"pins": 0, "x": 1, "y": 2, "null": 3, "isr": 6, "osr": 7}
    return (2 << 13) | ((delay & 31) << 8) | (srcs[src] << 5) | (cnt & 31)


def out(dst, cnt, delay=0):
    dsts = {"pins": 0, "x": 1, "y": 2, "null": 3, "pindirs": 4, "pc": 5, "isr": 6, "exec": 7}
    return (3 << 13) | ((delay & 31) << 8) | (dsts[dst] << 5) | (cnt & 31)


def push(iffull=0, block=1, delay=0):
    return (4 << 13) | ((delay & 31) << 8) | (0 << 7) | ((iffull & 1) << 6) | ((block & 1) << 5)


def pull(ifempty=0, block=1, delay=0):
    return (4 << 13) | ((delay & 31) << 8) | (1 << 7) | ((ifempty & 1) << 6) | ((block & 1) << 5)


def mov(dst, src, op="", delay=0):
    dsts = {"pins": 0, "x": 1, "y": 2, "exec": 4, "pc": 5, "isr": 6, "osr": 7}
    srcs = {"pins": 0, "x": 1, "y": 2, "null": 3, "status": 5, "isr": 6, "osr": 7}
    ops = {"": 0, "~": 1, "::": 2}
    return (5 << 13) | ((delay & 31) << 8) | (dsts[dst] << 5) | (ops[op] << 3) | srcs[src]


def set_(dst, data, delay=0):
    dsts = {"pins": 0, "x": 1, "y": 2, "pindirs": 4}
    return (7 << 13) | ((delay & 31) << 8) | (dsts[dst] << 5) | (data & 31)
