#!/usr/bin/env python3
"""Build headshot icons for browser tabs, home screens and the contact avatar.

Run with --tabs-only to reuse the committed square portrait. The full build
also recreates the avatar and mobile icons from the source headshot.
"""
from __future__ import annotations

import argparse
import hashlib
from pathlib import Path

from PIL import Image, ImageDraw

from portrait_matte import background_alpha, find_headshot, reconstruct_crown

REPO_ROOT = Path(__file__).resolve().parent.parent
STATIC = REPO_ROOT / "static"
ORIGINALS = STATIC / "originals"

BRAND = "#176447"
MASKABLE_GROUND = "#1F3D2B"

# Crop policy. A Haar box bounds the face - brow to chin - not the head, so
# padding it by a small factor lands the top edge partway up the hair and
# chops it flat. The crop is framed on the head instead: the matte already
# knows exactly which row the crown is on, so the box is placed off that
# measurement rather than off a guess at how much skull sits above the brow.
HEAD_CROP_RATIO = 1.46  # square side as a multiple of face-box height
HEAD_TOP_MARGIN = 0.07  # ground above the crown, as a fraction of the crop

# Output sizes
TAB_SIZES = (16, 32, 48)
APPLE_TOUCH_SIZE = 180
MASKABLE_SIZE = 512
AVATAR_SIZE = 512  # site contact avatar; 207 CSS px at 2x needs 414


# ------- Helpers -------
def detect_face_bbox(img_path: Path) -> tuple[int, int, int, int]:
    """Detect single face. Return (x, y, w, h)."""
    import cv2

    img = cv2.imread(str(img_path))
    if img is None:
        raise FileNotFoundError(f"could not read {img_path}")
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    cascade = cv2.CascadeClassifier(
        cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
    )
    faces = cascade.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=5, minSize=(80, 80))
    if len(faces) == 0:
        raise RuntimeError(f"no face found in {img_path}")
    # Pick the largest face (filter out cuff buttons, microphones, etc.)
    faces = sorted(faces, key=lambda b: b[2] * b[3], reverse=True)
    return tuple(int(v) for v in faces[0])


def crown_row(alpha: Image.Image) -> int:
    """First row carrying subject, i.e. the top of the head."""
    ap = alpha.load()
    for y in range(alpha.height):
        if any(ap[x, y] > 128 for x in range(0, alpha.width, 3)):
            return y
    return 0


def head_crop_box(
    size: tuple[int, int], face: tuple[int, int, int, int], top: int
) -> tuple[int, int, int, int]:
    """Square crop box holding the whole head, anchored at a measured top.

    Anchored at the top and allowed to run down into the collar: a square
    centred on the face box that reaches the chin also reaches above the
    crown, and one small enough to avoid that cuts the hair off flat. Putting
    the slack at the bottom is putting it where slack looks deliberate.

    Returns a box rather than an image so the photo and its alpha can be cut
    with exactly the same numbers.
    """
    iw, ih = size
    x, _, w, h = face
    cx = x + w // 2
    side = int(h * HEAD_CROP_RATIO)
    left = min(max(0, cx - side // 2), max(0, iw - side))
    # If the source cannot give a square that big, take the largest it can.
    side = min(side, iw - left, ih - top)
    return (left, top, left + side, top + side)


def tab_icons() -> None:
    """Frame the face closely, using the exact same input for both build modes."""
    with Image.open(ORIGINALS / "headshot-avatar.jpg") as source:
        if source.width != source.height:
            raise ValueError("The contact portrait must be square.")
        # Remove the collar and some hair, keeping both ears and the chin.
        side = round(source.width * .80)
        left = (source.width - side) // 2
        top = round(source.height * .135)
        face = source.convert("RGB").crop((left, top, left + side, top + side))

    mask = Image.new("L", face.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, side - 1, side - 1), radius=side // 4, fill=255)
    face.putalpha(mask)
    frames = []
    for size in TAB_SIZES:
        # Sample each frame from the original crop to preserve detail at 16px.
        frame = face.resize((size, size), Image.Resampling.LANCZOS)
        frames.append(frame)
        frame.save(STATIC / f"favicon-{size}.png", optimize=True)

    ico = STATIC / "favicon.ico"
    frames[-1].save(ico, sizes=[frame.size for frame in frames], append_images=frames[:-1])
    assert _ico_frame_sizes(ico) == [frame.size for frame in frames]
    with Image.open(ico) as image:
        for frame in frames:
            assert image.ico.getimage(frame.size).convert("RGBA").tobytes() == frame.tobytes()
    for name in [*(f"favicon-{n}.png" for n in TAB_SIZES), "favicon.ico"]:
        digest = hashlib.sha256((STATIC / name).read_bytes()).hexdigest()
        print(f"static/{name}?v={digest[:8]}")


def on_ground(rgb: Image.Image, alpha: Image.Image, size: int, ground: str) -> Image.Image:
    """Composite the matted subject onto a flat brand ground at `size` square."""
    canvas = Image.new("RGB", (size, size), ground)
    canvas.paste(
        rgb.resize((size, size), Image.LANCZOS),
        (0, 0),
        alpha.resize((size, size), Image.LANCZOS),
    )
    return canvas


def maskable_photo(rgb: Image.Image, alpha: Image.Image, size: int) -> Image.Image:
    """Matted subject on a safe-area-padded canvas for Android adaptive icons.

    Android crops adaptive icons into circles and rounded squares, so the
    meaningful content - the face - has to sit inside the inner 80% of the
    canvas. Two consequences:

    - The subject is matted rather than pasted as a square. A white photo tile
      on a green field turns into a white blob with green cardinal edges once
      the launcher applies its circle, which is not a design anyone chose.
    - It takes the tall crop, not the square one, so the shoulders run off the
      bottom edge. Stopping them at the safe-area line instead leaves a collar
      hovering in mid-air with ground visible underneath it.
    """
    canvas = Image.new("RGB", (size, size), MASKABLE_GROUND)
    inner = int(size * 0.80)
    inset = (size - inner) // 2
    scale = inner / rgb.width
    wh = (inner, int(round(rgb.height * scale)))
    canvas.paste(rgb.resize(wh, Image.LANCZOS), (inset, inset), alpha.resize(wh, Image.LANCZOS))
    return canvas


def _ico_frame_sizes(path: Path) -> list[tuple[int, int]]:
    """Read the frame table out of an .ico, to check what was actually written.

    Pillow reports only the frame it loaded, so `Image.open(...).info["sizes"]`
    will happily look right for a one-frame file. This reads the directory.
    """
    import struct

    data = path.read_bytes()
    _, _, count = struct.unpack("<HHH", data[:6])
    out = []
    for i in range(count):
        w, h = data[6 + i * 16], data[7 + i * 16]
        out.append((w or 256, h or 256))
    return sorted(out)


# ------- Main pipeline -------
def main() -> None:
    STATIC.mkdir(parents=True, exist_ok=True)
    ORIGINALS.mkdir(parents=True, exist_ok=True)

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tabs-only", action="store_true", help="Reuse the square JPEG and rebuild the tab icons only")
    if parser.parse_args().tabs_only:
        tab_icons()
        return

    portrait_src = find_headshot(REPO_ROOT)
    print(f"source: {portrait_src.relative_to(REPO_ROOT)}")

    # 1. Face detection, matte, then a head-framed square crop.
    #    Matting before cropping rather than after: the flood fill needs the
    #    background to reach the frame border, which a crop through the hair
    #    takes away.
    bbox = detect_face_bbox(portrait_src)
    portrait = Image.open(portrait_src).convert("RGB")
    alpha = background_alpha(portrait)
    padded, alpha = reconstruct_crown(portrait, alpha)
    # The photo's own pixels, composited through the alpha. There used to be a
    # decontamination pass here that blurred the image into its own outline to
    # kill white fringing; it left a grey halo round the hair that was worse
    # than the fringe. The alpha erodes a little harder instead.
    clean = padded

    # Put ground above the crown. Without it the head sits flush against the
    # icon's top edge and reads as a crop that missed, and this master happens
    # to be framed with the crown almost exactly on row 0, so there is nothing
    # above it to borrow.
    side = int(bbox[3] * HEAD_CROP_RATIO)
    margin = int(side * HEAD_TOP_MARGIN)
    crown = crown_row(alpha)
    lift = max(0, margin - crown)
    if lift:
        grown = Image.new("RGB", (clean.width, clean.height + lift), (255, 255, 255))
        grown.paste(clean, (0, lift))
        grown_a = Image.new("L", (alpha.width, alpha.height + lift), 0)
        grown_a.paste(alpha, (0, lift))
        clean, alpha = grown, grown_a

    box = head_crop_box(clean.size, bbox, top=crown + lift - margin)
    print(f"face box {bbox} -> head crop {box} (crown row {crown + lift}, margin {margin}px)")
    face_crop_1024 = clean.crop(box).resize((1024, 1024), Image.LANCZOS)
    face_alpha_1024 = alpha.crop(box).resize((1024, 1024), Image.LANCZOS)

    # The site's circular contact avatar, as a square asset rather than a
    # CSS trick. It used to be the hero photo zoomed 3.34x with its origin
    # pinned to face coordinates measured off a particular master; when the
    # photo changed, those numbers pointed at the wrong part of a different
    # person's frame and the avatar cropped his head off. A pre-framed square
    # cannot drift: the CSS just covers with it.
    avatar = clean.crop(box).resize((AVATAR_SIZE, AVATAR_SIZE), Image.LANCZOS)
    for fmt, ext, kw in (
        ("JPEG", "jpg", dict(quality=86, progressive=True)),
        ("WEBP", "webp", dict(quality=84, method=6)),
    ):
        out = ORIGINALS / f"headshot-avatar.{ext}"
        avatar.save(out, fmt, optimize=True, **kw)
        print(f"  static/originals/headshot-avatar.{ext} ({AVATAR_SIZE}px, {out.stat().st_size//1024} KB)")

    # Same columns, run to the bottom of the frame: the maskable icon needs
    # shoulders it can bleed off the canvas edge.
    tall = (box[0], box[1], box[2], clean.height)
    tall_rgb, tall_alpha = clean.crop(tall), alpha.crop(tall)

    tab_icons()

    # Apple touch icon - photo on the brand ground, 180x180, RGB.
    #    iOS masks this into a squircle and puts it on whatever wallpaper the
    #    owner has, so a studio-white ground would read as a cut-out sticker.
    apple = on_ground(face_crop_1024, face_alpha_1024, APPLE_TOUCH_SIZE, BRAND)
    apple.save(STATIC / "apple-touch-icon.png", "PNG", optimize=True)
    print("  static/apple-touch-icon.png (180x180, RGB)")

    # Maskable icon - photo on safe-area-padded canvas for Android
    masked = maskable_photo(tall_rgb, tall_alpha, MASKABLE_SIZE)
    masked.save(STATIC / "favicon-512-maskable.png", "PNG", optimize=True)
    print("  static/favicon-512-maskable.png (Android adaptive)")

    print()
    favicon_files = [
        "favicon-16.png", "favicon-32.png", "favicon-48.png",
        "favicon.ico", "apple-touch-icon.png",
        "favicon-512-maskable.png",
    ]
    total = sum((STATIC / n).stat().st_size for n in favicon_files if (STATIC / n).exists())
    print(f"total favicon byte budget: {total} B = {total/1024:.1f} KB")


if __name__ == "__main__":
    main()
