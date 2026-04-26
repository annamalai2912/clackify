from PIL import Image
import os

def inspect_image(path):
    if not os.path.exists(path):
        print(f"File {path} not found")
        return
    
    img = Image.open(path).convert("RGBA")
    width, height = img.size
    corners = [
        img.getpixel((0, 0)),
        img.getpixel((width-1, 0)),
        img.getpixel((0, height-1)),
        img.getpixel((width-1, height-1))
    ]
    print(f"Corners: {corners}")
    
    # Check if corners are similar (potential background)
    if all(c[3] == 255 for c in corners):
        print("Image has no transparency in corners.")
    else:
        print("Image already has transparency in corners.")

if __name__ == "__main__":
    inspect_image("key.png")
