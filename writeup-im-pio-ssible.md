---
title: "im-pio-ssible"
ctf: "OpenPandora CTF"
date: 2026-12-07
category: reverse
difficulty: hard
points: 500
flag_format: "HVM{...}"
author: "Team 672"
---

# Writeup: im-pio-ssible (500 pts)

## 1. Tổng quan bài toán

Bài yêu cầu viết **3 chương trình máy thu (receiver)** bằng **mã máy RP2040 PIO nguyên bản** (mã hóa JSON) chạy trên một trình giả lập RP2040 chính xác từng chu kỳ (cycle-accurate).

- Mỗi team (ở đây là **Team 672**) có cấu hình chân GPIO riêng được máy chủ trả về dưới dạng JSON cho từng màn.
- Mỗi màn có 1 bộ phát (transmitter) gửi **8 số bí mật**. Máy thu của ta phải giải mã đúng cả 8 số và đẩy vào **RX FIFO** của chính nó theo đúng thứ tự.
- Vượt qua lần lượt **Level 1 → Level 2 → Level 3** sẽ nhận được flag.

---

## 2. Giải mã định dạng JSON & Quy ước của Emulator

Dựa trên cấu hình 3 bộ phát và quá trình dò thực nghiệm, cấu trúc JSON cấu hình một PIO State Machine gồm các khóa sau:

| Khóa JSON | Ý nghĩa trên RP2040 PIO | Ghi chú quan trọng |
|---|---|---|
| `i` | Mảng byte chương trình PIO | Mỗi lệnh 16-bit lưu theo **Little-Endian** (2 byte/lệnh) |
| `gp` / `gpd` | Trạng thái / hướng chân GPIO ban đầu | Bitmask 32-bit (`1 << pin`) |
| `ob` / `ib` / `seb` | `OUT_BASE` / `IN_BASE` / `SET_BASE` | Chân cơ sở cho các lệnh `out`, `in`, `set` |
| `sb` / `sc` / `se` | `SIDESET_BASE` / số chân side-set / optional (`SIDE_EN`) | Trong emulator này, `sc` là số **chân** side-set, `se: true` chiếm thêm 1 bit enable → số bit delay còn lại là `5 - sc - (1 nếu se else 0)` |
| `j` | `JMP_PIN` | Chân điều kiện cho lệnh `jmp pin, addr` |
| `osd` / `isd` | `OUT_SHIFTDIR` / `IN_SHIFTDIR` | `true` = dịch phải (mặc định), `false` = dịch trái |
| `pt` / `ps` / `at` | `PULL_THRESH` / `PUSH_THRESH` / `AUTOPULL` | Ngưỡng dịch FIFO |
| `sh` | Chế độ dùng chung bus GPIO (`shared`) | Bắt buộc đặt `"sh": true` khi cần đọc/ghi chung chân GPIO với bộ phát (Level 1 & 2) |

> [!NOTE]
> Một điểm đặc biệt của hệ thống:
> 1. **RX FIFO của bộ phát được nối trực tiếp vào TX FIFO của máy thu** ở các màn bộ phát có gọi `push` (Level 2 & Level 3). Tức là dữ liệu bộ phát `push` ra có thể được máy thu đọc lại bằng lệnh `pull`.
> 2. Khi sai, server so sánh từ cuối lên (hoặc in lỗi lệch cuối cùng) theo định dạng `bad <got> != <expected>`, rất thuận lợi để kiểm chứng từng chu kỳ.

---

## 3. Phân tích & Ý tưởng giải chi tiết từng Level

### Level 1: Giao thức nối tiếp đồng bộ 16-bit (Side-set 2 chân)

#### Cấu hình & Disassembly của bộ phát (Team 672)

```json
{
  "i": [160, 159, 47, 247, 1, 126, 66, 17],
  "gp": 2048, "gpd": 2048,
  "osd": true, "pt": 32, "at": false,
  "ob": 10, "sb": 11, "sc": 2, "se": true, "sh": true
}
```

Với `sc = 2, se = true`, trường 5 bit `delay/sideset` (bit 12..8) được chia thành:
- **Bit 12**: bit enable (`1` = bật side-set)
- **Bit 11..10**: giá trị side-set 2 bit (bit 0 → **GPIO 11**, bit 1 → **GPIO 12**)
- **Bit 9..8**: delay 2 bit (`0..3`)

Giải mã 4 lệnh 16-bit Little-Endian:

```pio
0: 0x9fa0  pull block  side 0b11 [3]   ; 4 chu kỳ: kéo 1 số mới; GPIO 11 = 1
1: 0xf72f  set x, 15   side 0b01 [3]   ; 4 chu kỳ: đếm 16 bit;   GPIO 11 = 1
2: 0x7e01  out pins, 1 side 0b11 [2]   ; 3 chu kỳ: xuất bit k ra GPIO 10; GPIO 11 = 1
3: 0x1142  jmp x--, 2  side 0b00 [1]   ; 2 chu kỳ: giữ nguyên GPIO 10;    GPIO 11 = 0
```

#### Điểm mấu chốt (Key Insight)

- Vì `gpd = 2048 = (1 << 11)`, chỉ có **GPIO 11** thực sự được điều khiển xuất clock (GPIO 12 giữ mức cao cố định).
- Xét dạng sóng của **GPIO 11** cho mỗi số 16-bit:
  - Trước bit 0: `pull` (4 chu kỳ cao) + `set x, 15` (4 chu kỳ cao) + bit 0 `out` (3 chu kỳ cao) = **11 chu kỳ cao liên tục**, rồi sườn xuống `1 → 0` dài 2 chu kỳ ở lệnh `jmp x--, 2`.
  - Các bit 1..15: mỗi bit có **3 chu kỳ cao** (`out pins, 1`) nối tiếp **2 chu kỳ thấp** (`jmp x--, 2`).
- Quan sát quan trọng nhất:
  - Nếu bắt theo **sườn lên** trên GPIO 11 thì sẽ mất đồng bộ ở bit 0 (vì bit 0 không có sườn lên riêng mà dính liền vào 8 chu kỳ cao của `pull` và `set x, 15`).
  - Ngược lại, **sườn xuống (`1 → 0`)** trên GPIO 11 xuất hiện **đúng 16 lần cho mỗi số** (không dư, không thiếu một xung nào!). Và trong cả 2 chu kỳ thấp của `jmp x--, 2`, dữ liệu bit `k` trên **GPIO 10** vẫn được giữ nguyên ổn định.

#### Thiết kế máy thu Level 1 (8 lệnh)

Cấu hình: `{"ib": 10, "sh": true}` (mặc định `isd = true` dịch phải, khớp với `osd = true` gửi LSB trước của bộ phát).

```pio
0: set x, 15          ; 16 bit cho mỗi số
1: wait 1 gpio 11     ; chờ clock lên 1
2: wait 0 gpio 11     ; chờ sườn xuống (lúc này GPIO 10 giữ đúng bit k)
3: in pins, 1         ; dịch bit từ GPIO 10 vào bit 31 của ISR
4: jmp x--, 1         ; lặp đủ 16 bit -> 16 bit nằm ở ISR[31:16]
5: in null, 16        ; dịch phải thêm 16 bit -> đưa kết quả về ISR[15:0]
6: push block         ; đẩy số 16-bit vào RX FIFO
7: jmp 0              ; sang số tiếp theo
```

Kiểm chứng chu kỳ: mỗi vòng bit ở bộ phát dài `3 + 2 = 5` chu kỳ. Ở máy thu, sau khi `wait 0` kích hoạt ở chu kỳ 0 mức thấp: `in` chạy ở chu kỳ 1 mức thấp, `jmp x--` chạy ở chu kỳ 0 mức cao tiếp theo, `wait 1` qua ngay ở chu kỳ 1 mức cao, và `wait 0` chờ sẵn từ chu kỳ 2 mức cao. Giữa các số có tới 11 chu kỳ cao nên `in null, 16; push; jmp 0; set x, 15` (4 chu kỳ) chạy dư dả thời gian.

---

### Level 2: Kết hợp đọc FIFO nối tiếp & Side-channel thời gian (Handshake GPIO 10)

#### Cấu hình & Disassembly của bộ phát (Team 672)

```json
{
  "i": [160, 128, 39, 160, 199, 160, 0, 128, 160, 128, 71, 160, 8, 0, 72, 0, 135, 0, 201, 160, 0, 128, 1, 224, 10, 32],
  "ps": 32, "seb": 10, "sh": true
}
```

Giải mã 13 lệnh:

```pio
 0: pull block        ; kéo giá trị thứ nhất (~a)
 1: mov x, osr        ; x = ~a
 2: mov isr, osr      ; isr = ~a
 3: push noblock      ; đẩy #1 (~a) sang TX FIFO của máy thu
 4: pull block        ; kéo giá trị thứ hai (b)
 5: mov y, osr        ; y = b
 6: jmp 8             ; nhảy vào vòng lặp cộng kiểu pio_addition
 7: jmp x--, 8        ; giảm x đi 1 (luôn đi tới 8 dù x == 0 hay != 0)
 8: jmp y--, 7        ; lặp đúng b lần -> x = ~a - b
 9: mov isr, ~x       ; isr = ~(~a - b) = a + b
10: push noblock      ; đẩy #2 (a + b) sang TX FIFO của máy thu
11: set pins, 1       ; kéo GPIO 10 lên 1 (báo xong 1 cặp)
12: wait 0 gpio 10    ; chờ máy thu kéo GPIO 10 xuống 0 để sang cặp tiếp theo
```

#### Điểm mấu chốt (Key Insight)

1. **8 số bí mật được truyền thành 4 cặp** `(e[2k], e[2k+1])` (nên bộ phát chỉ phát đúng **4 xung** trên GPIO 10):
   - Số chẵn **`e[2k] = a + b`**: được bộ phát tính sẵn và đẩy ở lệnh `10: push noblock` (lần `pull` thứ 2 trong TX FIFO của máy thu). Lần `pull` thứ nhất là `~a` chỉ cần bỏ qua.
   - Số lẻ **`e[2k+1] = b`**: không được đẩy trực tiếp ra FIFO, mà chỉ tiết lộ qua **số vòng lặp** của cặp lệnh `7: jmp x--, 8` và `8: jmp y--, 7`.
2. **Đo `b` chính xác tỷ lệ 1:1 bằng vòng lặp 2 chu kỳ**:
   - Vòng lặp của bộ phát tốn đúng **`2 * b + 1` chu kỳ** (cộng 10 chu kỳ cố định của các lệnh `0..6` và `9..11`, tổng **`2 * b + 11` chu kỳ**).
   - Ở máy thu, nếu dùng lệnh `jmp pin` (cấu hình `"j": 10`) kết hợp thanh ghi đếm ngược `X` khởi tạo từ `0xFFFFFFFF` (`mov x, ~null`):
     ```pio
     loop:
       jmp pin, done   ; 1 chu kỳ: nếu GPIO 10 == 1 -> thoát
       jmp x--, loop   ; 1 chu kỳ: giảm X, quay lại (tổng đúng 2 chu kỳ/vòng!)
     ```
   - Vì mỗi vòng của máy thu cũng mất đúng **2 chu kỳ**, giá trị `~X` khi thoát vòng lặp sẽ bằng **`b + const`** với tỷ lệ 1:1 (không cần phép chia!).
3. **Căn chỉnh đúng chu kỳ cho cả cặp 0 và các cặp 1..3**:
   - Khi kết thúc cặp `k`, máy thu thực hiện `set pins, 0 [1]` (2 chu kỳ): ở chu kỳ 0, GPIO 10 xuống `0` làm bộ phát thoát `wait 0 gpio 10`; ở chu kỳ 1, bộ phát bắt đầu lệnh `0: pull block` (`t_TX = 0`).
   - Sau đó máy thu chạy `jmp 1` (`t_TX = 1`), `mov x, ~null [7]` (`t_TX = 2..9`), `mov y, y` (`t_TX = 10`) và vào `jmp pin` đúng tại **`t_TX = 11`**.
   - Với cặp 0 (bắt đầu từ `t = 0`), chỉ cần thêm 1 lệnh đệm `0: mov y, y [1]` (2 chu kỳ) trước vòng lặp là cặp 0 cũng vào `jmp pin` tại đúng **`t_TX = 11`**.
   - Nhờ vậy cả 4 cặp đều có sai số bằng **0 chu kỳ** (`~X == b` chính xác tuyệt đối).

#### Thiết kế máy thu Level 2 (13 lệnh)

Cấu hình: `{"j": 10, "seb": 10, "sh": true}`

```pio
 0: mov y, y [1]        ; căn pha 2 chu kỳ cho cặp đầu tiên (t = 0..1)
 1: mov x, ~null [7]    ; x = 0xFFFFFFFF + 7 chu kỳ trễ (t_TX = 2..9)
 2: mov y, y            ; +1 chu kỳ (t_TX = 10)
 3: jmp pin, 5          ; t_TX = 11: kiểm tra GPIO 10 == 1
 4: jmp x--, 3          ; vòng đếm 2 chu kỳ -> sau b vòng, ~x == b
 5: pull noblock        ; bỏ qua push #1 (~a) từ TX FIFO
 6: pull noblock        ; đọc push #2 (a + b = e[2k]) từ TX FIFO
 7: mov isr, osr
 8: push block          ; đẩy e[2k] vào RX FIFO
 9: mov isr, ~x
10: push block          ; đẩy e[2k+1] = b vào RX FIFO
11: set pins, 0 [1]     ; kéo GPIO 10 xuống 0 (handshake cho bộ phát)
12: jmp 1               ; sang cặp tiếp theo
```

---

### Level 3: Side-channel thời gian đến FIFO & Căn pha chống nhiễu

#### Cấu hình & Disassembly của bộ phát (Team 672)

```json
{
  "i": [160, 128, 0, 96, 2, 64, 70, 160, 132, 5, 0, 224, 0, 64, 3, 160, 32, 138],
  "isd": false, "osd": false, "seb": 29
}
```

Giải mã 9 lệnh:

```pio
0: pull block        ; 1 chu kỳ: kéo số bí mật V
1: out pins, 32      ; 1 chu kỳ: đưa 32 bit của V lên pins[0..31]
2: in pins, 2        ; 1 chu kỳ: đọc 2 bit thấp (pins[0..1] = V & 3) vào ISR
3: mov y, isr        ; 1 chu kỳ: y = b_k = V & 3 (0, 1, 2 hoặc 3)
4: jmp y--, 4 [5]    ; 6 * (b_k + 1) chu kỳ! (6 / 12 / 18 / 24 chu kỳ)
5: set pins, 0       ; 1 chu kỳ: seb=29, set_count=5 (mặc định) -> wrap mod 32 xóa pins 29,30,31,0,1!
6: in pins, 32       ; 1 chu kỳ: đọc lại V & ~3 (đã mất 2 bit thấp!)
7: mov pins, null    ; 1 chu kỳ: xóa sạch pins
8: push block [10]   ; 11 chu kỳ: đẩy (V & ~3) vào TX FIFO của máy thu (ở chu kỳ 0), nghỉ 10 chu kỳ
```

#### Phân tích chu kỳ & Thiết kế chống nhiễu (Key Insight)

1. **Thông tin bị giấu ở đâu?**
   - Dữ liệu đến TX FIFO của máy thu là `V & ~3` (chỉ mất đúng 2 bit thấp `b_k = V & 3`, đồng thời 3 bit cao `31..29` cũng bị xóa về `000`).
   - Thời điểm bộ phát gọi `8: push block [10]`:
     - **Số đầu tiên (`k = 0`)**: `t₀ = 4 + 6*(b₀ + 1) + 3 = 13 + 6*b₀` → rơi vào các mốc **`13, 19, 25, 31`**.
     - **Các số sau (`k = 1..7`)**: khoảng cách từ lần `push` trước đến lần `push` sau là `11 + 4 + 6*(b_k + 1) + 3 = 24 + 6*b_k` → rơi vào các mốc **`24, 30, 36, 42`**.
2. **Kỹ thuật poll FIFO không chặn bằng chính thanh ghi đếm `X`**:
   - Trên PIO, lệnh `pull noblock` sẽ lấy dữ liệu từ TX FIFO vào `OSR` nếu FIFO có dữ liệu, còn nếu FIFO rỗng thì nó **copy `X` vào `OSR`**.
   - Vì mọi giá trị từ bộ phát đều có `pins[31..29] = 000` (bị `set pins, 0` tại `seb = 29` xóa sạch), nếu ta khởi tạo `X = ~null = 0xFFFFFFFF` và đếm ngược (`0xFFFFFFFF, 0xFFFFFFFE, ...`) thì `X` luôn có 3 bit cao `111`, **không bao giờ trùng** với bất kỳ giá trị hợp lệ nào từ bộ phát!
   - Ta chỉ cần vòng lặp **đúng 6 chu kỳ/bước** (khớp 1:1 với bước nhảy `6` chu kỳ của `b_k`):
     ```pio
     poll:
       pull noblock       ; 1 chu kỳ: rỗng -> OSR = X; có dữ liệu -> OSR = V & ~3 (!= X)
       mov y, osr         ; 1 chu kỳ
       jmp x!=y, got_word ; 1 chu kỳ: khác X nghĩa là đã nhận được số!
       jmp x--, poll [2]  ; 3 chu kỳ -> tổng đúng 6 chu kỳ mỗi lần poll!
     ```
3. **Căn pha vào giữa cửa sổ `±3` chu kỳ để chống lệch nhịp (wobble) và chống trôi pha**:
   - Đề bài nhắc rằng Level 3 có dao động thời gian nhẹ giữa các lần chạy.
   - Nếu ta đặt lần `pull` đầu tiên (`m = 0`) của số 0 vào đúng **`t = 13 + 3 = 16`** (chính giữa mốc `13` của `b₀ = 0` và mốc `19` của `b₀ = 1`), các lần poll sẽ rơi vào `16, 22, 28, 34` — mỗi giá trị `b₀ ∈ {0,1,2,3}` đều có biên an toàn **`[-2, +3]` chu kỳ**!
   - Để giữ nguyên pha `+3` này qua suốt 8 số mà không bị trôi, tổng số chu kỳ từ lệnh `pull noblock` thành công của số `k-1` đến lệnh `pull noblock` đầu tiên (`m = 0`) của số `k` phải bằng đúng **`D = 24` chu kỳ** (khớp chính xác phần hằng số của `24 + 6*b_k`).
4. **Ghép 2 bit thấp `b_k = ~X` với 30 bit cao của `OSR` trong 4 lệnh PIO**:
   Với cấu hình `"isd": true, "osd": true` (cả hai đều dịch phải):
   - `out null, 2`: loại bỏ 2 bit `00` ở đáy `OSR` → `OSR` còn `V >> 2` ở 30 bit thấp.
   - `mov x, ~x`: biến đếm `X` thành `b_k ∈ {0, 1, 2, 3}`.
   - `in x, 2`: đẩy 2 bit `b_k` vào `ISR[31:30]`.
   - `in osr, 30`: dịch phải `ISR` 30 bit (đưa `b_k` về đúng `ISR[1:0]`), đồng thời đưa `OSR[29:0]` (`V >> 2`) vào `ISR[31:2]` → **`ISR = ((V >> 2) << 2) | b_k = V`**.

#### Thiết kế máy thu Level 3 (13 lệnh)

Cấu hình: `{"isd": true, "osd": true}`

```pio
 0: mov y, y [14]      ; t = 0..14 (15 chu kỳ)
 1: mov x, ~null       ; t = 15 (1 chu kỳ): x = 0xFFFFFFFF (~x = 0)
 2: pull noblock       ; t = 16 (m=0), 22 (m=1), 28 (m=2), 34 (m=3)
 3: mov y, osr         ; +1 chu kỳ
 4: jmp x!=y, 6        ; +2 chu kỳ: nhận được số -> nhảy tới 6
 5: jmp x--, 2 [2]     ; +3..+5 chu kỳ (tổng 6 chu kỳ/vòng poll)
 6: out null, 2        ; +3 chu kỳ: OSR = V >> 2
 7: mov x, ~x          ; +4 chu kỳ: x = m = b_k = V & 3
 8: mov isr, null      ; +5 chu kỳ: xóa ISR
 9: in x, 2            ; +6 chu kỳ: ISR[31:30] = b_k
10: in osr, 30         ; +7 chu kỳ: ISR = V (ghép hoàn chỉnh 32 bit)
11: push block [13]    ; +8..+21 chu kỳ (14 chu kỳ): đẩy V vào RX FIFO
12: jmp 1              ; +22 chu kỳ -> `1: mov x, ~null` (+23) -> `2: pull noblock` (+24!)
```

---

## 4. Script giải hoàn chỉnh (1 file độc lập)

```python
import json
import socket
import time

HOST = "ctf.openpandora.tech"
PORT = 18166
TEAM_ID = "672"


# --- RP2040 PIO Instruction Encoders ---
def encode_le(words):
    out = []
    for w in words:
        out.extend([w & 0xFF, (w >> 8) & 0xFF])
    return out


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
    return (4 << 13) | ((delay & 31) << 8) | ((iffull & 1) << 6) | ((block & 1) << 5)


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


# --- 3 Receivers for Team 672 ---
def build_level1():
    prog = [
        set_("x", 15),           # 0: 16 bit
        wait(1, "gpio", 11),     # 1: chờ clock cao
        wait(0, "gpio", 11),     # 2: chờ sườn xuống (GPIO 10 giữ đúng bit k)
        in_("pins", 1),          # 3: đọc GPIO 10
        jmp(1, "x--"),           # 4: lặp 16 lần
        in_("null", 16),         # 5: dịch phải 16 bit về ISR[15:0]
        push(),                  # 6: đẩy số đã thu
        jmp(0),                  # 7: số tiếp theo
    ]
    return {"i": encode_le(prog), "ib": 10, "sh": True}


def build_level2():
    prog = [
        mov("y", "y", delay=1),          # 0: căn pha cặp 0 (2 chu kỳ)
        mov("x", "null", "~", delay=7),  # 1: x = 0xFFFFFFFF (+7 chu kỳ)
        mov("y", "y"),                   # 2: +1 chu kỳ -> vào jmp pin đúng t_TX = 11
        jmp(5, "pin"),                   # 3: kiểm tra GPIO 10 == 1
        jmp(3, "x--"),                   # 4: vòng đếm 2 chu kỳ -> ~x == b
        pull(0, 0),                      # 5: bỏ qua ~a
        pull(0, 0),                      # 6: lấy a + b = e[2k]
        mov("isr", "osr"),               # 7
        push(),                          # 8: đẩy e[2k]
        mov("isr", "x", "~"),            # 9: b = e[2k+1]
        push(),                          # 10: đẩy e[2k+1]
        set_("pins", 0, delay=1),        # 11: handshake GPIO 10 về 0
        jmp(1),                          # 12: cặp tiếp theo
    ]
    return {"i": encode_le(prog), "j": 10, "seb": 10, "sh": True}


def build_level3():
    prog = [
        mov("y", "y", delay=14),         # 0: t = 0..14 (15 chu kỳ)
        mov("x", "null", "~"),           # 1: t = 15, x = 0xFFFFFFFF
        pull(0, 0),                      # 2: poll tại t = 16, 22, 28, 34 (căn giữa ±3)
        mov("y", "osr"),                 # 3: +1
        jmp(6, "x!=y"),                  # 4: +2 -> khác X nghĩa là đã nhận V & ~3
        jmp(2, "x--", delay=2),          # 5: +3..+5 -> vòng lặp đúng 6 chu kỳ
        out("null", 2),                  # 6: +3 -> OSR = V >> 2
        mov("x", "x", "~"),              # 7: +4 -> x = V & 3
        mov("isr", "null"),              # 8: +5
        in_("x", 2),                     # 9: +6 -> ISR[31:30] = V & 3
        in_("osr", 30),                  # 10: +7 -> ISR = ((V >> 2) << 2) | (V & 3) = V
        push(0, 1, delay=13),            # 11: +8..+21 (14 chu kỳ)
        jmp(1),                          # 12: +22 -> `1: mov` (+23) -> `2: pull` (+24!)
    ]
    return {"i": encode_le(prog), "isd": True, "osd": True}


def solve():
    for attempt in range(1, 6):
        t0 = time.time()
        print(f"=== Attempt {attempt} ===")
        s = socket.create_connection((HOST, PORT), timeout=20)
        s.settimeout(35)
        s.recv(4096)  # "Team ID: "
        s.sendall((TEAM_ID + "\n").encode())
        f = s.makefile("r", encoding="utf-8", errors="replace")

        for lvl, builder in [(1, build_level1), (2, build_level2), (3, build_level3)]:
            prompt = f.readline().strip()
            print(f"[L{lvl}] TX: {prompt[:80]}...")
            s.sendall((json.dumps(builder()) + "\n").encode())
            resp = f.readline().strip()
            print(f"[{time.time() - t0:.1f}s] [L{lvl}] RESP: {resp}")
            if "success" not in resp:
                break
        else:
            flag_line = f.readline().strip()
            print(f"[{time.time() - t0:.1f}s] {flag_line}")
            f.close()
            s.close()
            return

        f.close()
        s.close()


if __name__ == "__main__":
    solve()
```

---

## 5. Kết quả thực tế & Flag

```text
=== Attempt 1 ===
[30.8s] >> success
[30.8s] >> res: HVM{2c4f16405d3049d51387e72a}
```

### Flag

```
HVM{2c4f16405d3049d51387e72a}
```
