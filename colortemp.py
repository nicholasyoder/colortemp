#!/usr/bin/env python3
"""Batch color temperature adjustment for images packed in a zip file."""

import argparse
import math
import os
import sys
import tempfile
import zipfile
from pathlib import Path

from PIL import Image

IMAGE_EXTENSIONS = {'.jpg', '.jpeg', '.png', '.tiff', '.tif', '.webp', '.bmp'}


def kelvin_to_rgb(kelvin):
    """Tanner Helland's blackbody approximation, returns (r, g, b) in [0, 255]."""
    t = kelvin / 100.0

    r = 255.0 if t <= 66 else max(0.0, min(255.0, 329.698727446 * (t - 60) ** -0.1332047592))

    if t <= 66:
        g = max(0.0, min(255.0, 99.4708025861 * math.log(t) - 161.1195681661))
    else:
        g = max(0.0, min(255.0, 288.1221695283 * (t - 60) ** -0.0755148492))

    if t >= 66:
        b = 255.0
    elif t <= 19:
        b = 0.0
    else:
        b = max(0.0, min(255.0, 138.5177312231 * math.log(t - 10) - 305.0447927307))

    return r, g, b


def channel_lut(multiplier):
    return [min(255, int(round(i * multiplier))) for i in range(256)]


def adjust_image(image, r_mult, g_mult, b_mult):
    luts = channel_lut(r_mult) + channel_lut(g_mult) + channel_lut(b_mult)

    if image.mode == 'RGBA':
        r, g, b, a = image.split()
        rgb = Image.merge('RGB', (r, g, b)).point(luts)
        return Image.merge('RGBA', (*rgb.split(), a))
    elif image.mode == 'RGB':
        return image.point(luts)
    elif image.mode in ('L', 'LA'):
        return image  # grayscale — no color to shift
    else:
        return image.convert('RGB').point(luts)


def process_zip(zip_path, output_dir, original_temp, intended_temp):
    zip_path = Path(zip_path).resolve()
    output_dir = Path(output_dir).resolve()
    output_dir.mkdir(parents=True, exist_ok=True)

    r_orig, g_orig, b_orig = kelvin_to_rgb(original_temp)
    r_int,  g_int,  b_int  = kelvin_to_rgb(intended_temp)
    r_mult = r_orig / r_int if r_int else 1.0
    g_mult = g_orig / g_int if g_int else 1.0
    b_mult = b_orig / b_int if b_int else 1.0

    print(f"Color temp: {original_temp}K → {intended_temp}K  "
          f"(R×{r_mult:.3f}  G×{g_mult:.3f}  B×{b_mult:.3f})")

    with tempfile.TemporaryDirectory() as tmpdir:
        print(f"Extracting {zip_path.name}...")
        with zipfile.ZipFile(zip_path) as zf:
            zf.extractall(tmpdir)

        image_files = sorted(
            p for p in Path(tmpdir).rglob('*')
            if p.suffix.lower() in IMAGE_EXTENSIONS
        )

        if not image_files:
            print("No image files found in zip.")
            return

        print(f"Processing {len(image_files)} image(s) → {output_dir}")
        for src in image_files:
            rel = src.relative_to(tmpdir)
            dst = output_dir / rel
            dst.parent.mkdir(parents=True, exist_ok=True)

            try:
                img = Image.open(src)
                out = adjust_image(img, r_mult, g_mult, b_mult)

                save_kwargs = {}
                if src.suffix.lower() in ('.jpg', '.jpeg'):
                    save_kwargs['quality'] = 95
                    save_kwargs['subsampling'] = 0
                    exif = img.info.get('exif')
                    if exif:
                        save_kwargs['exif'] = exif

                out.save(dst, **save_kwargs)
                print(f"  {rel}")
            except Exception as exc:
                print(f"  ERROR {rel}: {exc}", file=sys.stderr)

    print("Done.")


def main():
    parser = argparse.ArgumentParser(
        description="Adjust color temperature of all images in a zip file."
    )
    parser.add_argument('zip_file', help='Input zip file')
    parser.add_argument('output_dir', nargs='?',
                        help='Output directory (default: same directory as zip)')
    parser.add_argument('--original-temp', type=int, default=6500, metavar='K',
                        help='Source color temperature in Kelvin (default: 6500)')
    parser.add_argument('--intended-temp', type=int, default=4700, metavar='K',
                        help='Target color temperature in Kelvin (default: 4700)')
    args = parser.parse_args()

    if not os.path.isfile(args.zip_file):
        print(f"Error: file not found: {args.zip_file}", file=sys.stderr)
        sys.exit(1)

    output_dir = args.output_dir or str(Path(args.zip_file).parent)
    process_zip(args.zip_file, output_dir, args.original_temp, args.intended_temp)


if __name__ == '__main__':
    main()
