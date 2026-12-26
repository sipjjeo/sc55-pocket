#!/usr/bin/env python3
# gen_cjk_font.py — 从 i18n.c 收集汉字，生成 12x12 点阵字体头文件 src/font_cjk.h
import re, sys
from PIL import Image, ImageDraw, ImageFont

SRC = "src/i18n.c"
OUT = "src/font_cjk.h"
OUT_S = "src/font_cjk_s.h"
FONT = "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"
SIZE = 12
THRESH = 96
CELL = 12
SIZE_S = 10
CELL_S = 10

text = open(SRC, encoding="utf-8").read()
chars = {c for c in text if ord(c) > 0x2000 or c in "·"}
# 曲名（MIDI meta 0x03）是任意文本：补假名 + GB2312 一级 + JIS 第一水准
for cp in range(0x3041, 0x3097): chars.add(chr(cp))
for cp in range(0x30A1, 0x30FB): chars.add(chr(cp))
for cp in range(0xFF61, 0xFFA0): chars.add(chr(cp))
for hi in range(0xB0, 0xD8):
    for lo in range(0xA1, 0xFF):
        try: chars.add(bytes([hi, lo]).decode("gb2312"))
        except Exception: pass
for hi in range(0xB0, 0xD0):
    for lo in range(0xA1, 0xFF):
        try: chars.add(bytes([hi, lo]).decode("euc_jp"))
        except Exception: pass
chars = sorted(chars, key=ord)
print("chars:", len(chars))

def build(size, cell, out, prefix, comment, tname="cjk_glyph_t"):
  font = ImageFont.truetype(FONT, size)
  glyphs = []
  for ch in chars:
    img = Image.new("L", (48, 48), 0)
    d = ImageDraw.Draw(img)
    d.text((12, 12), ch, font=font, fill=255)
    bb = img.getbbox()
    rows = [0] * cell
    if bb:
        g = img.crop(bb)
        w, h = g.size
        if w > cell:  # 过宽则水平压缩
            g = g.resize((cell, h))
            w = cell
        if h > cell:
            g = g.resize((w, cell))
            h = cell
        ox = (cell - w) // 2
        oy = (cell - h) // 2
        px = g.load()
        for y in range(h):
            bits = 0
            for x in range(w):
                if px[x, y] >= THRESH:
                    bits |= 1 << (cell - 1 - (x + ox))
            rows[y + oy] = bits & ((1 << cell) - 1)
    glyphs.append((ord(ch), rows))

  with open(out, "w", encoding="utf-8") as f:
    f.write(comment)
    f.write(" * 字符集来源：src/i18n.c；渲染：Noto Sans CJK SC %dpx；阈值 %d */\n" % (size, THRESH))
    f.write("#pragma once\n#include <stdint.h>\n\n")
    f.write("typedef struct { uint32_t cp; uint16_t bits[%d]; } %s;\n\n" % (cell, tname))
    f.write("static const %s %s[%d] = {\n" % (tname, prefix, len(glyphs)))
    for cp, rows in glyphs:
        f.write("    { 0x%04x, { %s } },\n" % (cp, ", ".join("0x%03x" % r for r in rows)))
    f.write("};\n")
    f.write("#define %s_COUNT %d\n" % (prefix.upper(), len(glyphs)))
  print("wrote", out, "glyphs:", len(glyphs))

# 12px 那份由 tools/gen_font.py（抗锯齿）负责，这里只生成 10px 小号字库
build(SIZE_S, CELL_S, OUT_S, "cjk_glyphs_s",
      "/* font_cjk_s.h — 10x10 小号汉字点阵（紧凑行高用，自动生成，勿手改）\n", "cjk_glyph_s_t")