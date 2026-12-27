#!/usr/bin/env python3
"""生成 GitHub / Release 用的项目封面（1600x900）。

底图是暗色霓虹背景，右侧嵌入实机 320x170 面板截图（3x 最近邻放大，保持点阵硬边），
左侧是标题与卖点。所有文案都是本脚本画上去的，截图是实机帧缓冲原样内容。
"""
import os
import sys
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 1600, 900
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BACKDROP = os.path.join(ROOT, "artwork", "cover-backdrop.png")
SHOT = os.path.join(ROOT, "store", "screenshots", "store_panel.png")
OUT = os.path.join(ROOT, "artwork", "sc55-pocket-cover.png")

VER = "v3.4.7"
AMBER = (255, 158, 32)
AMBER_DIM = (214, 132, 40)
GREY = (168, 172, 180)
CJK = "/usr/share/fonts/opentype/noto/NotoSansCJK-Black.ttc"
CJK_R = "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"
CJK_M = "/usr/share/fonts/opentype/noto/NotoSansCJK-Medium.ttc"
MONO_B = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"


def font(path, size, index=0):
    try:
        return ImageFont.truetype(path, size, index=index)
    except Exception:
        return ImageFont.load_default()


def main():
    if not os.path.exists(BACKDROP):
        sys.exit("missing backdrop: %s" % BACKDROP)
    base = Image.open(BACKDROP).convert("RGB")
    # cover-crop 到 16:9
    r = max(W / base.width, H / base.height)
    base = base.resize((int(base.width * r + 0.5), int(base.height * r + 0.5)), Image.LANCZOS)
    left = (base.width - W) // 2
    top = (base.height - H) // 2
    canvas = base.crop((left, top, left + W, top + H))

    # 左侧压暗，保证文字对比度
    veil = Image.new("L", (W, H), 0)
    dv = ImageDraw.Draw(veil)
    for x in range(0, 900):
        dv.line([(x, 0), (x, H)], fill=int(190 * (1 - x / 900.0)))
    canvas = Image.composite(Image.new("RGB", (W, H), (4, 5, 9)), canvas, veil.point(lambda v: v))

    # 实机截图 + 边框 + 光晕
    shot = Image.open(SHOT).convert("RGB").resize((896, 476), Image.NEAREST)
    pad, radius = 14, 18
    bezel = Image.new("RGB", (896 + pad * 2, 476 + pad * 2), (12, 10, 9))
    mask = Image.new("L", bezel.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, bezel.width - 1, bezel.height - 1], radius, fill=255)
    inner = Image.new("L", bezel.size, 0)
    ImageDraw.Draw(inner).rounded_rectangle([pad, pad, bezel.width - pad - 1, bezel.height - pad - 1], 8, fill=255)
    bezel.paste(shot, (pad, pad), inner.crop((pad, pad, pad + 896, pad + 476)))

    sx, sy = 656, 236
    glow = Image.new("RGB", (bezel.width + 160, bezel.height + 160), (0, 0, 0))
    gm = Image.new("L", glow.size, 0)
    ImageDraw.Draw(gm).rounded_rectangle([80, 80, glow.width - 81, glow.height - 81], 24, fill=255)
    gm = gm.filter(ImageFilter.GaussianBlur(38))
    from PIL import ImageChops
    tint = Image.new("RGB", glow.size, (255, 120, 10))
    region = canvas.crop((sx - 80, sy - 80, sx - 80 + glow.width, sy - 80 + glow.height))
    canvas.paste(ImageChops.add(region, Image.composite(tint, Image.new("RGB", glow.size), gm)), (sx - 80, sy - 80))
    canvas.paste(bezel, (sx, sy), mask)

    d = ImageDraw.Draw(canvas)

    # 顶部小标签
    tag_f = font(MONO_B, 22)
    d.text((84, 96), "CARDPUTERZERO  ·  AARCH64  ·  DEBIAN 13", font=tag_f, fill=AMBER_DIM)
    d.line([(84, 132), (84 + 470, 132)], fill=(70, 52, 34), width=2)

    # 标题
    d.text((80, 190), "SC-55", font=font(CJK, 104), fill=(255, 255, 255))
    d.text((80, 296), "POCKET", font=font(CJK, 104), fill=AMBER)

    # 副标题
    d.text((86, 424), "真机 GS/GM 音源引擎，塞进掌机", font=font(CJK_M, 34), fill=(232, 234, 238))
    d.text((86, 474), "Native Nuked-SC55 engine · 32000 Hz", font=font(CJK_R, 25), fill=GREY)

    # 卖点
    feats = [
        "741×268 点阵液晶 1:1 等比复刻",
        "目录浏览曲库 · 248 首 Roland 集",
        "ALSA 直出 24-bit · 欠载 0",
    ]
    fy = 546
    for t in feats:
        d.ellipse([90, fy + 12, 102, fy + 24], fill=AMBER)
        d.text((122, fy), t, font=font(CJK_R, 25), fill=(206, 208, 214))
        fy += 44

    # 版本 chip
    chip_f = font(MONO_B, 26)
    cw = d.textlength(VER, font=chip_f)
    d.rounded_rectangle([84, 760, 84 + cw + 44, 760 + 50], 25, outline=(120, 78, 32), width=2)
    d.text((84 + 22, 772), VER, font=chip_f, fill=AMBER)
    d.text((84 + cw + 66, 774), "github.com/sipjjeo/sc55-pocket", font=font(CJK_R, 24), fill=GREY)

    canvas.save(OUT, optimize=True)
    print("wrote", OUT, canvas.size)


if __name__ == "__main__":
    main()