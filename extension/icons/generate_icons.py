"""
Generate MeetMind AI extension icons as simple PNG files.
Uses only built-in libraries (no PIL required).
Creates minimal valid PNG files with a gradient circle design.
"""
import struct
import zlib

def create_icon(size, filename):
    """Create a simple PNG icon with a brain-themed gradient circle."""
    # Colors
    bg = (108, 92, 231)        # Purple background (#6C5CE7)
    ring = (162, 155, 254)     # Light purple ring (#A29BFE)
    center = (9, 132, 227)    # Blue center (#0984E3)

    # Generate pixel data
    raw_data = bytearray()
    cx, cy = size / 2, size / 2
    r_outer = size * 0.42
    r_mid = size * 0.3
    r_inner = size * 0.18

    for y in range(size):
        raw_data.append(0)  # PNG filter byte (None)
        for x in range(size):
            dx = x - cx + 0.5
            dy = y - cy + 0.5
            dist = (dx * dx + dy * dy) ** 0.5

            if dist <= r_inner:
                raw_data.extend(center)
                raw_data.append(255)
            elif dist <= r_mid:
                raw_data.extend(ring)
                raw_data.append(255)
            elif dist <= r_outer:
                raw_data.extend(bg)
                raw_data.append(255)
            else:
                # Rounded corner background
                corner_r = size * 0.15
                in_rect = True

                # Check corners
                corners = [(corner_r, corner_r), (size - corner_r, corner_r),
                          (corner_r, size - corner_r), (size - corner_r, size - corner_r)]
                for cxx, cyy in corners:
                    if ((x < corner_r or x >= size - corner_r) and
                        (y < corner_r or y >= size - corner_r)):
                        cdx = x - cxx + 0.5
                        cdy = y - cyy + 0.5
                        if (cdx * cdx + cdy * cdy) ** 0.5 > corner_r:
                            in_rect = False
                            break

                if in_rect:
                    # Darker purple background
                    raw_data.extend((87, 75, 185))
                    raw_data.append(255)
                else:
                    raw_data.extend((0, 0, 0, 0))  # Transparent

    # Build PNG file
    def make_chunk(chunk_type, data):
        chunk = chunk_type + data
        return struct.pack('>I', len(data)) + chunk + struct.pack('>I', zlib.crc32(chunk) & 0xffffffff)

    # PNG signature
    png = b'\x89PNG\r\n\x1a\n'

    # IHDR
    ihdr_data = struct.pack('>IIBBBBB', size, size, 8, 6, 0, 0, 0)  # 8-bit RGBA
    png += make_chunk(b'IHDR', ihdr_data)

    # IDAT
    compressed = zlib.compress(bytes(raw_data), 9)
    png += make_chunk(b'IDAT', compressed)

    # IEND
    png += make_chunk(b'IEND', b'')

    with open(filename, 'wb') as f:
        f.write(png)
    print(f"Created {filename} ({size}x{size})")

if __name__ == "__main__":
    import os
    script_dir = os.path.dirname(os.path.abspath(__file__))
    for s in [16, 32, 48, 128]:
        create_icon(s, os.path.join(script_dir, f"icon{s}.png"))
    print("All icons generated!")
