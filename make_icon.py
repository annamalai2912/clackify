"""
Run this once to generate assets/icon.ico
pip install Pillow  (already in requirements)
"""
from pathlib import Path
from PIL import Image, ImageDraw

def make_icon():
    Path("assets").mkdir(exist_ok=True)
    if not Path("key.png").exists():
        print("Error: key.png not found in current directory.")
        return

    source = Image.open("key.png").convert("RGBA")
    sizes = [16, 32, 48, 64, 128, 256]
    images = []
    for size in sizes:
        # Resize maintaining aspect ratio
        img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        temp = source.copy()
        temp.thumbnail((size, size), Image.Resampling.LANCZOS)
        # Center it
        ofs_x = (size - temp.width) // 2
        ofs_y = (size - temp.height) // 2
        img.paste(temp, (ofs_x, ofs_y), temp)
        images.append(img)
    
    images[0].save("assets/icon.ico", format="ICO", sizes=[(s, s) for s in sizes])
    print("Icon saved to assets/icon.ico")

if __name__ == "__main__":
    make_icon()
