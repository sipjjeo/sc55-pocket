#!/usr/bin/env python3
# gen_font2.py — 补充字库：10px 紧凑抗锯齿字库 + 16px 粗体标识字库
#
#  * 10px（font_small.h）：状态条、左栏小标签、电平表刻度等次要文字用。
#    12px 的字在 12px 高的状态条里会顶出下边界，10px 才放得下且留出呼吸。
#  * 16px Bold（font_logo.h）：面板左上角 "SC-55" 丝印用。原来的做法是把 12px
#    字库 2x 放大（gfx_text2），会被 LCD 边框切掉半个字且笔画发虚。
#  * 两套都保持 4bit 灰度抗锯齿 + ASCII 比例步进，和 12px 主字库同一套绘制路径。
import re
from PIL import Image, ImageDraw, ImageFont

REG = "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"
BOLD = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
SRCS = ["src/i18n.c", "src/ui.c", "src/main.c", "src/smf.c", "src/eq.c"]


def render(ch, cell_w, cell_h, baseline, fnt):
    img = Image.new("L", (cell_w + 10, cell_h + 10), 0)
    ImageDraw.Draw(img).text((3, 3 + baseline), ch, font=fnt, fill=255, anchor="ls")
    return img.crop((3, 3, 3 + cell_w, 3 + cell_h))


def pack(g, cell_w, cell_h):
    nb = (cell_w + 1) // 2
    out = []
    for y in range(cell_h):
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


def table_str(table, typename, cell_w, cell_h, rows, adv):
    nb = (cell_w + 1) // 2
    s = []
    if adv:
        s.append("typedef struct { uint32_t cp; uint8_t adv; uint8_t bmp[%d]; } %s;\n"
                 % (cell_h * nb, typename))
    else:
        s.append("typedef struct { uint32_t cp; uint8_t bmp[%d]; } %s;\n" % (cell_h * nb, typename))
    s.append("static const %s %s[%d] = {\n" % (typename, table, len(rows)))
    for row in rows:
        if adv:
            cp, a, bmp = row
            s.append("    { 0x%04x, %d, { %s } },\n" % (cp, a, ",".join("0x%02x" % b for b in bmp)))
        else:
            cp, bmp = row
            s.append("    { 0x%04x, { %s } },\n" % (cp, ",".join("0x%02x" % b for b in bmp)))
    s.append("};\n")
    s.append("#define %s_COUNT %d\n\n" % (table.upper(), len(rows)))
    return "".join(s)


def write_header(path, title, defs, body):
    with open(path, "w", encoding="utf-8") as f:
        f.write("/* %s\n * 由 tools/gen_font2.py 生成（4bit 灰度抗锯齿），勿手改 */\n" % title)
        f.write("#pragma once\n#include <stdint.h>\n\n")
        for k, v in defs:
            f.write("#define %s %d\n" % (k, v))
        f.write("\n")
        f.write(body)
    print("wrote", path)


def collect_cjk():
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
    return sorted(chars, key=ord)


def build_small():
    size, cell_h, cell_w, baseline = 10, 10, 10, 8
    fnt = ImageFont.truetype(REG, size)
    chars = collect_cjk()
    crows, miss = [], []
    for ch in chars:
        g = render(ch, cell_w, cell_h, baseline, fnt)
        if g.getbbox() is None:
            miss.append(ch)
            continue
        crows.append((ord(ch), pack(g, cell_w, cell_h)))

    lrows = []
    for cp in range(0x20, 0x7F):
        g = render(chr(cp), cell_w, cell_h, baseline, fnt)
        bb = g.getbbox()
        if cp == 0x20 or bb is None:
            lrows.append((cp, 3, pack(g, cell_w, cell_h)))
            continue
        adv = max(2, min(cell_w, bb[2] + 1))
        lrows.append((cp, adv, pack(g, cell_w, cell_h)))

    body = (table_str("sm_cjk_glyphs", "sm_cjk_glyph_t", cell_w, cell_h, crows, False) +
            table_str("sm_lat_glyphs", "sm_lat_glyph_t", cell_w, cell_h, lrows, True))
    defs = [("FONT_CELL_W_SM", cell_w), ("FONT_CELL_H_SM", cell_h),
            ("FONT_ROW_BYTES_SM", (cell_w + 1) // 2),
            ("FONT_CELL_W_SML", cell_w), ("FONT_CELL_H_SML", cell_h),
            ("FONT_ROW_BYTES_SML", (cell_w + 1) // 2)]
    write_header("src/font_small.h", "font_small.h — 10px 抗锯齿字库（汉字 10x10 + ASCII 比例宽度）", defs, body)
    print("  cjk:", len(crows), "lat:", len(lrows))
    if miss:
        print("SMALL MISSING:", "".join(miss))


def build_logo():
    size, cell_h, cell_w, baseline = 16, 16, 16, 13
    fnt = ImageFont.truetype(BOLD, size)
    lrows = []
    for cp in range(0x20, 0x7F):
        g = render(chr(cp), cell_w, cell_h, baseline, fnt)
        bb = g.getbbox()
        if cp == 0x20 or bb is None:
            lrows.append((cp, 5, pack(g, cell_w, cell_h)))
            continue
        adv = max(4, min(cell_w, bb[2] + 1))
        lrows.append((cp, adv, pack(g, cell_w, cell_h)))
    body = table_str("lg_lat_glyphs", "lg_lat_glyph_t", cell_w, cell_h, lrows, True)
    defs = [("FONT_CELL_W_LG", cell_w), ("FONT_CELL_H_LG", cell_h),
            ("FONT_ROW_BYTES_LG", (cell_w + 1) // 2)]
    write_header("src/font_logo.h", "font_logo.h — ASCII 16px Bold 比例宽度（面板丝印用）", defs, body)


if __name__ == "__main__":
    build_small()
    build_logo()
