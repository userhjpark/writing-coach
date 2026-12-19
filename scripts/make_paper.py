"""Make the crumpled-paper background tile: static/paper.png (a seamless 512x512 grey image).

    .venv/bin/python scripts/make_paper.py [--out static/paper.png]

Made from nothing but random numbers (fixed seed), no stock image. The recipe:
  1. Flat facets: random points on a torus (distances wrap around, so the tile repeats), each point owning the patch
     nearest to it. Every facet gets its own small tilt, so under one lamp it is lighter or darker than its neighbours.
     Two sizes of facets (big folds, small crumples) are mixed.
  2. Creases: a dark line where two facets meet (where the nearest and the second-nearest point are almost equally far).
  3. A faint fibre grain (band-limited noise, made in the frequency domain so it wraps too).
The result sits just under mid grey (128; the average is about 121). Laid over the blue gradient with CSS
`background-blend-mode: soft-light`, mid grey changes nothing, so the blues stay the blues (the average shifts by about
three levels out of 255) and only the light and shadow of the paper show. Shadows are strong, highlights faint.
numpy and Pillow are needed only to make the tile; the app itself just serves the finished PNG.
"""
import argparse
from pathlib import Path

import numpy as np
from PIL import Image

N = 512
AMPLITUDE = 20  # grey levels of one standard deviation of the shadows: subtle, so text stays very readable
HIGHLIGHT = 0.06  # highlights are squeezed to this fraction: on the dark blue a bright spot would cost the cream text its contrast
SEED = 11
LIGHT = np.array([-0.5, -0.6, 0.62])


def periodic_noise(rng, cycles, n=N):
    """Band-limited noise that wraps around: filtering in the frequency domain keeps it periodic."""
    spectrum = np.fft.fft2(rng.standard_normal((n, n)))
    freq = np.fft.fftfreq(n) * n
    radius = np.hypot(*np.meshgrid(freq, freq))
    spectrum *= np.exp(-0.5 * (radius / cycles) ** 2) * (radius > 0.5)
    out = np.fft.ifft2(spectrum).real
    return out / out.std()


def blur(a, sigma):
    """Gaussian blur that wraps around (a product in the frequency domain)."""
    freq = np.fft.fftfreq(a.shape[0])
    k = np.exp(-2 * (np.pi * sigma) ** 2 * (freq[None, :] ** 2 + freq[:, None] ** 2))
    return np.fft.ifft2(np.fft.fft2(a) * k).real


def facets(rng, count, tilt, crease_width, n=N):
    """(shade, crease) of `count` flat facets: each facet's brightness under the lamp, and 1 on the lines between facets."""
    points = rng.random((count, 2)) * n
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float32)
    nearest = np.full((n, n), np.inf, np.float32)
    second = np.full((n, n), np.inf, np.float32)
    owner = np.zeros((n, n), np.int32)
    for i, (py, px) in enumerate(points):
        dy = np.abs(yy - py)
        dx = np.abs(xx - px)
        d = np.hypot(np.minimum(dy, n - dy), np.minimum(dx, n - dx))
        closer = d < nearest
        second = np.where(closer, nearest, np.minimum(second, d))
        owner = np.where(closer, i, owner)
        nearest = np.where(closer, d, nearest)
    tilts = rng.normal(0, tilt, (count, 2))
    normals = np.concatenate([-tilts, np.ones((count, 1))], axis=1)
    normals /= np.linalg.norm(normals, axis=1, keepdims=True)
    shade = (normals @ (LIGHT / np.linalg.norm(LIGHT)))[owner]
    return shade, np.exp(-(second - nearest) / crease_width)


def standardise(a):
    return (a - a.mean()) / a.std()


def build():
    """The tile as a uint8 array (N x N, mid grey 128)."""
    rng = np.random.default_rng(SEED)
    big_shade, big_crease = facets(rng, 64, 0.38, 2.4)
    small_shade, small_crease = facets(rng, 230, 0.34, 1.5)
    shade = blur(0.7 * standardise(big_shade) + 0.35 * standardise(small_shade), 0.9)
    creases = blur(0.8 * big_crease + 0.5 * small_crease, 0.8)
    fibre = periodic_noise(rng, 90) * 0.12 + periodic_noise(rng, 14) * 0.18
    height = standardise(shade - 0.9 * creases + fibre)
    height = np.where(height > 0, height * HIGHLIGHT, height)  # paper: dark creases and shadows, a mostly flat lit surface
    return np.clip(128 + AMPLITUDE * height, 0, 255).round().astype(np.uint8)


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default=str(Path(__file__).resolve().parent.parent / "static" / "paper.png"))
    args = parser.parse_args(argv)
    Image.fromarray(build(), mode="L").save(args.out, optimize=True)
    print(f"wrote {args.out}")


if __name__ == "__main__":
    main()
