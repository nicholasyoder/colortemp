# colortemp

Batch color temperature adjustment for images packed in a zip file. Useful for making photos look cooler (more blue) or warmer.

## Requirements

- Python 3.x
- [Pillow](https://python-pillow.org/)

```bash
pip install Pillow
```

## Usage

```bash
python colortemp.py <zip_file> [output_dir] [--original-temp K] [--intended-temp K]
```

Processed images are saved to `output_dir`, defaulting to the same directory as the zip file. Any subdirectory structure inside the zip is preserved.

**Arguments:**

| Argument | Default | Description |
|---|---|---|
| `zip_file` | — | Input zip file |
| `output_dir` | zip's directory | Where to write the adjusted images |
| `--original-temp` | `6500` | Color temperature the images are assumed to have (K) |
| `--intended-temp` | `4700` | Target color temperature (K) |

Lower intended temperature → cooler/bluer. Higher → warmer/more orange.

**Examples:**

```bash
# Default: 6500K → 4700K, output alongside the zip
python colortemp.py photos.zip

# Custom shift
python colortemp.py photos.zip --original-temp 6500 --intended-temp 5500

# Custom output directory
python colortemp.py photos.zip ~/Desktop/adjusted
```

## Supported formats

JPEG, PNG, TIFF, WebP, BMP. JPEG EXIF metadata is preserved.

## How it works

Uses [Tanner Helland's blackbody approximation](https://tannerhelland.com/2012/09/18/convert-temperature-rgb-algorithm-code.html) to convert color temperatures to RGB values, then derives per-channel multipliers (`original / intended`) and applies them via a lookup table.
