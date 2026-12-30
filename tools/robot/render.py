"""Renders the robot poses and packs them into public/img/robot/*.webp.

Needs Python 3.13: pip install bpy==5.3.1 pillow, then
    python tools/robot/render.py /tmp/robot-frames
Takes about 5 minutes on 4 cores. The model, poses and lights are in robot.py.
"""
import os, sys
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '../../public/img/robot')
TMP = os.path.abspath(sys.argv[1])
exec(open(os.path.join(HERE, 'robot.py')).read())
os.makedirs(TMP, exist_ok=True); os.makedirs(OUT, exist_ok=True)

camera(.35, 6.95, 4.9, 560, 512)
for i in range(6): shot(WAVE(-.5 + 1.5 * ease(i / 5)), f'{TMP}/w{i:02d}.png')
camera(1.15, 4.5, 9.3, 645, 1000)
for i in range(30): shot(ring(i), f'{TMP}/g{i:02d}.png')

sheet = Image.new('RGBA', (516 * 6, 800 * 5))
for i in range(30):
    sheet.paste(Image.open(f'{TMP}/g{i:02d}.png').resize((516, 800), Image.LANCZOS), ((i % 6) * 516, (i // 6) * 800))
sheet.save(f'{OUT}/robot-guide-v1.webp', quality=62, alpha_quality=85, method=5)
sheet = Image.new('RGBA', (560 * 6, 512))
for i in range(6): sheet.paste(Image.open(f'{TMP}/w{i:02d}.png'), (i * 560, 0))
sheet.save(f'{OUT}/robot-wave-v1.webp', quality=82, method=5)
