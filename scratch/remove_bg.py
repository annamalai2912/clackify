from PIL import Image, ImageOps
import numpy as np

def remove_background(input_path, output_path):
    img = Image.open(input_path).convert("RGBA")
    data = np.array(img)
    
    # Simple heuristic: pixels that are very bright (near white) are likely background
    # Given the corners we saw, they are around 235-253
    # Let's use a threshold. Anything where R, G, B > 220 is likely background.
    
    # Calculate mask: (R > 220) & (G > 220) & (B > 220)
    # Actually, a better way is to check the distance from white
    r, g, b, a = data[:,:,0], data[:,:,1], data[:,:,2], data[:,:,3]
    
    # Identify background (light pixels)
    # The corners were (236, 236, 235), (253, 252, 253), etc.
    # We can use a threshold of 200 to be safe, or 230 if the logo is light.
    # Let's assume the logo is darker than the background.
    
    bg_mask = (r > 200) & (g > 200) & (b > 200)
    
    # Set alpha to 0 for background
    data[bg_mask, 3] = 0
    
    new_img = Image.fromarray(data)
    
    # Optional: Crop to content
    # Get bounding box of non-transparent area
    bbox = new_img.getbbox()
    if bbox:
        new_img = new_img.crop(bbox)
    
    new_img.save(output_path)
    print(f"Background removed and saved to {output_path}")

if __name__ == "__main__":
    remove_background("key.png", "key.png")
