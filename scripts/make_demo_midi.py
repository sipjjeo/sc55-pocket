#!/usr/bin/env python3
"""生成演示用 SMF（GS：钢琴琶音 + 弦乐垫 + 鼓），用于预览与冒烟测试。"""
import struct, pathlib, math

def vlq(n):
    out = bytearray([n & 0x7F])
    n >>= 7
    while n:
        out.insert(0, (n & 0x7F) | 0x80)
        n >>= 7
    return bytes(out)

def track(events):
    """events: [(abs_tick, bytes)]"""
    last = 0
    data = bytearray()
    for t, msg in events:
        data += vlq(t - last) + msg
        last = t
    data += vlq(0) + b"\xff\x2f\x00"
    return b"MTrk" + struct.pack(">I", len(data)) + bytes(data)

PPQ = 96
def t(bar, beat, tick=0):
    return int((bar * 4 + beat) * PPQ + tick)

# 和弦进行：C - Am - F - G
chords = [
    ([60, 64, 67], [36, 43]),
    ([57, 60, 64], [33, 45]),
    ([53, 57, 60], [29, 41]),
    ([55, 59, 62], [31, 43]),
]

ev1 = [(0, b"\xf0\x05\x7e\x7f\x09\x01\xf7"), (0, b"\xf0\x0a\x41\x10\x42\x12\x40\x00\x7f\x00\x41\xf7")]
ev1 += [(0, b"\xff\x51\x03" + (500000).to_bytes(3, "big"))]
ev1 += [(0, bytes([0xff, 0x03, 0x0d]) + b"SC-55 DEMO GS")]
# 钢琴：8 分音符琶音，8 小节
for bar in range(8):
    notes = chords[bar % 4][0]
    seq = [notes[0], notes[1], notes[2], notes[1] + 12, notes[2], notes[1], notes[0], notes[1] + 12]
    for k, nn in enumerate(seq):
        tick = t(bar, k // 2, (k % 2) * PPQ // 2)
        vel = 96 if k % 4 == 0 else 74
        ev1.append((tick, bytes([0x90, nn, vel])))
        ev1.append((tick + PPQ // 2 - 8, bytes([0x80, nn, 0])))

# 弦乐垫（Ch2）
ev1.append((0, bytes([0xB1, 0x07, 84])))
ev1.append((0, bytes([0xB1, 0x5B, 70])))
ev1.append((0, bytes([0xC1, 48])))
for bar in range(8):
    for nn in chords[bar % 4][0]:
        ev1.append((t(bar, 0), bytes([0x91, nn + 12, 58])))
    for nn in chords[bar % 4][0]:
        ev1.append((t(bar + 1, 0) - 4, bytes([0x81, nn + 12, 0])))

# 鼓（Ch10）
ev1.append((0, bytes([0xB9, 0x07, 100])))
for bar in range(8):
    for beat in range(4):
        ev1.append((t(bar, beat), bytes([0x99, 36, 108 if beat % 2 == 0 else 80])))
        ev1.append((t(bar, beat, PPQ // 2), bytes([0x99, 42, 64])))
        ev1.append((t(bar, beat, PPQ // 2 + 24), bytes([0x89, 42, 0])))
        ev1.append((t(bar, beat, PPQ // 2 + 26), bytes([0x89, 36, 0])))

ev1.sort(key=lambda x: x[0])
data = track(ev1)
hdr = b"MThd" + struct.pack(">IHHH", 6, 0, 1, PPQ)
out = pathlib.Path(__file__).resolve().parent.parent / "assets" / "demo-gs.mid"
out.parent.mkdir(exist_ok=True)
# 强制 format 0 单轨
out.write_bytes(b"MThd" + struct.pack(">IHHH", 6, 0, 1, PPQ) + data)
print("written", out, out.stat().st_size, "bytes")