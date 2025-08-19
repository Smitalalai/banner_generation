import asyncio
import io
import os
import tempfile
from typing import List

from PIL import Image, ImageDraw, ImageFont


class FfmpegAvailabilityError(RuntimeError):
    pass


async def _ensure_ffmpeg_available() -> None:
    proc = await asyncio.create_subprocess_exec(
        "ffmpeg", "-version",
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    await proc.communicate()
    if proc.returncode != 0:
        raise FfmpegAvailabilityError("ffmpeg is not available on PATH")


def _render_slide(image_bytes: bytes, offer_text: str, aspect_ratio: str) -> bytes:
    base = Image.open(io.BytesIO(image_bytes)).convert("RGBA")

    # Fit to aspect ratio by letterboxing
    ar_w, ar_h = [int(x) for x in aspect_ratio.split(":", 1)]
    target_w, target_h = 1280, int(1280 * ar_h / ar_w)
    if target_h % 2 == 1:
        target_h += 1

    base.thumbnail((target_w, target_h))
    canvas = Image.new("RGBA", (target_w, target_h), (0, 0, 0, 255))
    off_x = (target_w - base.width) // 2
    off_y = (target_h - base.height) // 2
    canvas.alpha_composite(base, (off_x, off_y))

    draw = ImageDraw.Draw(canvas)
    font = ImageFont.load_default()
    text = offer_text
    bbox = draw.textbbox((0, 0), text, font=font)
    text_w = bbox[2] - bbox[0]
    text_h = bbox[3] - bbox[1]
    pad = 12
    rect = (
        (target_w - text_w) // 2 - pad,
        target_h - text_h - 24 - pad,
        (target_w + text_w) // 2 + pad,
        target_h - 24 + pad,
    )
    draw.rectangle(rect, fill=(0, 0, 0, 200))
    draw.text(((target_w - text_w) // 2, target_h - text_h - 24), text, fill=(255, 255, 255, 255), font=font)

    out = io.BytesIO()
    canvas.convert("RGB").save(out, format="JPEG", quality=90)
    return out.getvalue()


async def compose_short_ad_video(
    image_bytes_list: List[bytes],
    offer_text: str,
    aspect_ratio: str,
    duration_seconds: int,
    output_path: str,
) -> None:
    await _ensure_ffmpeg_available()

    if not image_bytes_list:
        # Create a single blank slide if no images provided
        blank = Image.new("RGB", (1280, 720), (0, 0, 0))
        buf = io.BytesIO()
        blank.save(buf, format="JPEG")
        image_bytes_list = [buf.getvalue()]

    slides = [
        _render_slide(b, offer_text=offer_text, aspect_ratio=aspect_ratio)
        for b in image_bytes_list
    ]

    # Determine per-slide duration
    per_slide = max(1.5, duration_seconds / max(1, len(slides)))

    with tempfile.TemporaryDirectory() as tmpdir:
        list_file = os.path.join(tmpdir, "files.txt")
        for idx, data in enumerate(slides, start=1):
            path = os.path.join(tmpdir, f"slide_{idx:02d}.jpg")
            with open(path, "wb") as f:
                f.write(data)
        with open(list_file, "w") as f:
            for idx in range(1, len(slides) + 1):
                f.write(f"file 'slide_{idx:02d}.jpg'\n")
                f.write(f"duration {per_slide}\n")

        # Duplicate last file without duration per ffmpeg concat demuxer rules
        with open(list_file, "a") as f:
            f.write(f"file 'slide_{len(slides):02d}.jpg'\n")

        os.makedirs(os.path.dirname(output_path), exist_ok=True)

        cmd = [
            "ffmpeg",
            "-y",
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            list_file,
            "-vf",
            "fps=30,format=yuv420p",
            "-movflags",
            "+faststart",
            output_path,
        ]

        proc = await asyncio.create_subprocess_exec(*cmd, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE)
        stdout, stderr = await proc.communicate()
        if proc.returncode != 0:
            raise RuntimeError(f"ffmpeg failed: {stderr.decode('utf-8', errors='ignore')}")

