#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 LightningOS
# SPDX-License-Identifier: Apache-2.0
import math
import pathlib
import random
import sys

from PIL import Image, ImageDraw, ImageFilter

ROOT = pathlib.Path(__file__).resolve().parent.parent
W, H = 1440, 3200


def rgb(value):
    return tuple(int(value[i:i + 2], 16) for i in (1, 3, 5))


def sky(top, bottom):
    ramp = Image.linear_gradient('L').resize((W, H))
    return Image.composite(Image.new('RGB', (W, H), rgb(bottom)),
                           Image.new('RGB', (W, H), rgb(top)), ramp)


def shadowed(image, draw_shape, color, blur=60, drop=40, strength=110):
    mask = Image.new('L', (W, H), 0)
    draw_shape(ImageDraw.Draw(mask))
    shade = mask.transform((W, H), Image.AFFINE, (1, 0, 0, 0, 1, -drop))
    shade = shade.filter(ImageFilter.GaussianBlur(blur)).point(lambda v: v * strength // 255)
    image.paste((0, 0, 0), (0, 0), shade)
    soft = mask.filter(ImageFilter.GaussianBlur(1.2))
    image.paste(color if isinstance(color, Image.Image) else rgb(color), (0, 0), soft)


def glow(image, x, y, radius, color, strength=200):
    mask = Image.new('L', (W, H), 0)
    ImageDraw.Draw(mask).ellipse([x - radius, y - radius, x + radius, y + radius], fill=strength)
    image.paste(rgb(color), (0, 0), mask.filter(ImageFilter.GaussianBlur(radius / 2)))


def ridge(base, height, waves, phase):
    points = [(x, base + height * (math.sin(x / W * math.tau * waves + phase)
                                   + 0.4 * math.sin(x / W * math.tau * waves * 2.3 + phase * 2)))
              for x in range(0, W + 9, 8)]
    return points + [(W + 8, H), (0, H)]


def harbor():
    image = sky('#04101c', '#0f4a6e')
    glow(image, 1050, 760, 420, '#7fd4ff', 150)
    shadowed(image, lambda d: d.ellipse([940, 650, 1160, 870], fill=255), '#e8f7ff', 30, 0, 60)
    for i, color in enumerate(['#12679a', '#0d5683', '#0a4369', '#07304d', '#051f33']):
        shadowed(image, lambda d: d.polygon(ridge(1900 + i * 240, 90 - i * 8, 1.1 + i * 0.2,
                                                  i * 1.9), fill=255), color)
    return image


def moss():
    image = sky('#eef2e0', '#cdd9b4')
    rng = random.Random(7)
    colors = ['#a9bd85', '#8aa368', '#6b864e', '#4d6838', '#314a25']
    for i, color in enumerate(colors):
        base = 1300 + i * 420

        def blob(draw):
            for _ in range(7):
                x, y = rng.randrange(-100, W + 100), base + rng.randrange(-90, 70)
                r = rng.randrange(170, 330)
                draw.ellipse([x - r, y - r, x + r, y + r], fill=255)
            draw.polygon(ridge(base + 60, 40, 1.4, i * 2.1), fill=255)

        shadowed(image, blob, color, 70, -30, 90)
    return image


def orchid():
    image = sky('#fff0f5', '#f3cfe0')
    colors = ['#f6b8d2', '#ec93bb', '#d96fa3', '#bb528c', '#8f3a73', '#5e2857']
    for i, color in enumerate(colors):
        reach = 1500 - i * 215

        def petals(draw):
            points = []
            for step in range(721):
                a = step / 720 * math.tau
                r = reach * (0.78 + 0.22 * abs(math.cos(a * 3 + i * 0.26)))
                points.append((W * 0.5 + r * math.cos(a), H * 0.68 + r * math.sin(a)))
            draw.polygon(points, fill=255)

        shadowed(image, petals, color, 50, 30, 80)
    return image


def graphite():
    image = sky('#2b2a38', '#101017')
    draw = ImageDraw.Draw(image)
    rng = random.Random(11)
    step = 260
    grid = {(c, r): (c * step + rng.randrange(-90, 90) - 100,
                     r * step + rng.randrange(-90, 90) - 100)
            for c in range(W // step + 3) for r in range(H // step + 3)}
    for c in range(W // step + 2):
        for r in range(H // step + 2):
            a, b = grid[c, r], grid[c + 1, r]
            d, e = grid[c, r + 1], grid[c + 1, r + 1]
            for tri in ((a, b, d), (b, e, d)):
                y = sum(p[1] for p in tri) / 3 / H
                light = 1 - y * 0.6 + rng.uniform(-0.12, 0.12)
                fill = tuple(max(0, min(255, int(v * light))) for v in (62, 60, 82))
                if rng.random() < 0.035:
                    fill = rgb('#8f7fe0')
                draw.polygon(tri, fill=fill)
    return image


def marigold():
    image = sky('#fff3d1', '#ffc56b')
    glow(image, W // 2, 1500, 700, '#fff8e4', 190)
    shadowed(image, lambda d: d.ellipse([370, 1150, 1070, 1850], fill=255), '#f08a24', 60, 0, 40)
    for i, color in enumerate(['#e9a23b', '#cf7f27', '#a95d1c', '#7d4015', '#52280f']):
        shadowed(image, lambda d: d.polygon(ridge(1950 + i * 250, 120, 0.7 + i * 0.13,
                                                  i * 2.6 + 1), fill=255), color, 45, -20, 90)
    return image


def ultraviolet():
    image = sky('#07030f', '#1b0b33')
    glow(image, 200, 900, 620, '#6a2cff', 130)
    glow(image, 1300, 2300, 700, '#c21f9e', 120)
    lines = Image.new('RGB', (W, H), (0, 0, 0))
    draw = ImageDraw.Draw(lines)
    for i in range(34):
        t = i / 33
        color = tuple(int(a + (b - a) * t) for a, b in zip(rgb('#7d5cff'), rgb('#ff5ccd')))
        points = [(x, 1300 + i * 34 + 420 * math.sin(x / W * 4.2 + t * 2.4)
                   * math.cos(t * 1.7 + x / W * 1.3)) for x in range(-8, W + 9, 8)]
        draw.line(points, fill=color, width=4, joint='curve')
    bloom = lines.filter(ImageFilter.GaussianBlur(18))
    for layer in (bloom, bloom, lines):
        inverse = Image.eval(image, lambda v: 255 - v)
        inverse.paste((0, 0, 0), (0, 0), layer.convert('L'))
        image = Image.composite(Image.eval(inverse, lambda v: 255 - v), image,
                                layer.convert('L'))
        image.paste(layer, (0, 0), layer.convert('L').point(lambda v: v * 3 // 4))
    return image


WALLS = {
    'harbor-tide': harbor,
    'moss-garden': moss,
    'orchid-bloom': orchid,
    'graphite-facets': graphite,
    'marigold-dusk': marigold,
    'ultraviolet-flow': ultraviolet,
}


def main():
    for name in sys.argv[1:] or WALLS:
        folder = ROOT / 'themes' / name
        folder.mkdir(parents=True, exist_ok=True)
        image = WALLS[name]()
        image.save(folder / 'wallpaper.jpg', quality=92, subsampling=0)
        image.resize((360, 800), Image.LANCZOS).save(folder / 'preview.jpg', quality=85)
        print(name)


if __name__ == '__main__':
    main()
