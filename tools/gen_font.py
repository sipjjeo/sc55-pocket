#!/usr/bin/env python3
# gen_font.py — 统一 12px 抗锯齿字库生成器
#
#  * 汉字与 ASCII 用同一款字（Noto Sans CJK SC）、同一字号（12px）、同一条基线，
#    界面上不再出现"中文 10px / 英文 12px"的大小不一。
#  * 灰度 4bit（16 级）抗锯齿，绘制时用 gfx_blend 混色，消除锯齿。
#  * 每个字固定渲染在 em 框内（不做 bbox 缩放），字面大小与基线严格一致。
import re
from PIL import Image, ImageDraw, ImageFont

FONT = "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"
SIZE = 12
CELL_H = 12
CJK_W = 12
LAT_W = 12
BASELINE = 10                 # 基线所在行（0 起）
SRCS = ["src/i18n.c", "src/ui.c", "src/main.c", "src/smf.c", "src/eq.c"]

OUT_CJK = "src/font_cjk.h"
OUT_LAT = "src/font_latin.h"

font = ImageFont.truetype(FONT, SIZE)
font_lat = ImageFont.truetype(FONT, SIZE)   # 与汉字同字号，视觉才协调


def render(ch, cell_w, fnt=None):
    img = Image.new("L", (cell_w + 10, CELL_H + 10), 0)
    ImageDraw.Draw(img).text((3, 3 + BASELINE), ch, font=fnt or font, fill=255, anchor="ls")
    return img.crop((3, 3, 3 + cell_w, 3 + CELL_H))


def pack(g, cell_w):
    nb = (cell_w + 1) // 2
    out = []
    for y in range(CELL_H):
        line = bytearray(nb)
        for x in range(cell_w):
            v = g.getpixel((x, y))
            a = min(15, (v * 15 + 127) // 255)
            if x & 1:
                line[x >> 1] |= a
            else:
                line[x >> 1] |= a << 4
        out.extend(line)
    return out


def emit(path, table, typename, cell_w, comment, rows, suffix="", adv=False):
    nb = (cell_w + 1) // 2
    with open(path, "w", encoding="utf-8") as f:
        f.write(comment)
        f.write(" * 由 tools/gen_font.py 生成（Noto Sans CJK SC %dpx，4bit 灰度抗锯齿），勿手改 */\n" % SIZE)
        f.write("#pragma once\n#include <stdint.h>\n\n")
        f.write("#define FONT_CELL_W%s %d\n#define FONT_CELL_H%s %d\n#define FONT_ROW_BYTES%s %d\n\n"
                % (suffix, cell_w, suffix, CELL_H, suffix, nb))
        if adv:
            f.write("typedef struct { uint32_t cp; uint8_t adv; uint8_t bmp[%d]; } %s;\n\n" % (CELL_H * nb, typename))
        else:
            f.write("typedef struct { uint32_t cp; uint8_t bmp[%d]; } %s;\n\n" % (CELL_H * nb, typename))
        f.write("static const %s %s[%d] = {\n" % (typename, table, len(rows)))
        for row in rows:
            if adv:
                cp, a, bmp = row
                f.write("    { 0x%04x, %d, { %s } },\n" % (cp, a, ",".join("0x%02x" % b for b in bmp)))
            else:
                cp, bmp = row
                f.write("    { 0x%04x, { %s } },\n" % (cp, ",".join("0x%02x" % b for b in bmp)))
        f.write("};\n")
        f.write("#define %s_COUNT %d\n" % (table.upper(), len(rows)))
    print("wrote", path, "glyphs:", len(rows))


def extra_chars():
    """曲名用的扩展字符集：假名 + GB2312 一级汉字 + JIS X 0208 第一水准。
    MIDI 里的曲子名（meta 0x03）是任意文本，只按源码里出现过的字建库
    会把日文/中文曲名画成空白，所以这里补一份常用字覆盖。"""
    s = set()
    for cp in range(0x3041, 0x3097): s.add(chr(cp))      # 平假名
    for cp in range(0x30A1, 0x30FB): s.add(chr(cp))      # 片假名
    for cp in range(0xFF61, 0xFFA0): s.add(chr(cp))      # 半角片假名
    for hi in range(0xB0, 0xD8):                         # GB2312 一级汉字
        for lo in range(0xA1, 0xFF):
            try: s.add(bytes([hi, lo]).decode("gb2312"))
            except Exception: pass
    for hi in range(0xB0, 0xD0):                         # JIS 第一水准汉字
        for lo in range(0xA1, 0xFF):
            try: s.add(bytes([hi, lo]).decode("euc_jp"))
            except Exception: pass
    return s


def collect():
    chars = set()
    for p in SRCS:
        try:
            text = open(p, encoding="utf-8").read()
        except OSError:
            continue
        for m in re.finditer(r'"([^"\\]*(?:\\.[^"\\]*)*)"', text):
            for ch in m.group(1):
                if ord(ch) > 0x7F:
                    chars.add(ch)
    for ch in "·—…、。，：；！？（）《》“”‘’【】›":
        chars.add(ch)
    chars |= extra_chars()
    return sorted(chars, key=ord)


chars = collect()
print("cjk chars:", len(chars))
rows = []
miss = []
for ch in chars:
    g = render(ch, CJK_W)
    if g.getbbox() is None:
        miss.append(ch)
        continue
    rows.append((ord(ch), pack(g, CJK_W)))
emit(OUT_CJK, "cjk_glyphs", "cjk_glyph_t", CJK_W,
     "/* font_cjk.h — 汉字/全角字符 12x12（4bit 抗锯齿）", rows)

# ASCII 走比例宽度、与汉字同字号（12px）：
#   * 字模保持原始左留白（不裁切，避免宽字被切右半边）
#   * 步进收到"墨迹右边界 +1"，消除 i/I/. 后面的空洞
#   * 单元宽 12（最大墨迹 W/m = 11px），保证不裁切
lrows = []
for cp in range(0x20, 0x7F):
    g = render(chr(cp), LAT_W, font_lat)
    bb = g.getbbox()
    if cp == 0x20 or bb is None:
        lrows.append((cp, 4, pack(g, LAT_W)))
        continue
    adv = max(3, min(LAT_W, bb[2] + 1))
    lrows.append((cp, adv, pack(g, LAT_W)))
emit(OUT_LAT, "lat_glyphs", "lat_glyph_t", LAT_W,
     "/* font_latin.h — ASCII 12px 比例宽度（4bit 抗锯齿，与汉字同款同号同基线）", lrows, "_LAT", True)

if miss:
    print("MISSING:", "".join(miss))