"""Erzeugt icon.png, icon.ico und icon.icns. Braucht Pillow."""

from pathlib import Path

from PIL import Image, ImageDraw

HERE = Path(__file__).parent
image = Image.new("RGBA", (1024, 1024))
draw = ImageDraw.Draw(image)
draw.rounded_rectangle((64, 64, 960, 960), 200, fill="#15181d")
draw.rounded_rectangle((184, 184, 840, 840), 130, fill="#1f8a3b", outline="#35b558", width=20)
draw.line((340, 530, 470, 660, 700, 380), fill="white", width=80, joint="curve")
for x, y in ((340, 530), (700, 380)):
    draw.ellipse((x - 40, y - 40, x + 40, y + 40), fill="white")
image.resize((256, 256), Image.Resampling.LANCZOS).save(
    HERE.parent / "src" / "keyboard_tester" / "icon.png")
image.save(HERE / "icon.ico", sizes=[(n, n) for n in (16, 32, 48, 64, 128, 256)])
image.save(HERE / "icon.icns")
