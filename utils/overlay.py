from dataclasses import dataclass
from typing import Optional, Tuple
import io

from PIL import Image, ImageDraw, ImageFont


@dataclass
class BrandOverlayConfig:
    offer_text: str
    palette_primary: str
    palette_secondary: str
    palette_accent: Optional[str] = None
    logo_png_bytes: Optional[bytes] = None
    font_family: str = "DejaVuSans"


def _parse_hex_color(value: str) -> Tuple[int, int, int]:
    v = value.strip().lstrip("#")
    if len(v) == 3:
        v = "".join([c * 2 for c in v])
    r = int(v[0:2], 16)
    g = int(v[2:4], 16)
    b = int(v[4:6], 16)
    return (r, g, b)


def _load_font(font_family: str, size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    try:
        return ImageFont.truetype(font_family, size=size)
    except Exception:
        return ImageFont.load_default()


def _draw_rounded_rectangle(
    draw: ImageDraw.ImageDraw,
    xy: Tuple[int, int, int, int],
    radius: int,
    fill: Tuple[int, int, int, int],
) -> None:
    left, top, right, bottom = xy
    draw.rounded_rectangle(xy, radius=radius, fill=fill)


def apply_brand_overlays_to_image(base_png_bytes: bytes, cfg: BrandOverlayConfig) -> bytes:
    base_img = Image.open(io.BytesIO(base_png_bytes)).convert("RGBA")
    width, height = base_img.size

    overlay = Image.new("RGBA", base_img.size, (255, 255, 255, 0))
    draw = ImageDraw.Draw(overlay)

    # Draw bottom banner strip for text
    strip_height = max(80, int(height * 0.14))
    primary_rgb = _parse_hex_color(cfg.palette_primary)
    secondary_rgb = _parse_hex_color(cfg.palette_secondary)
    strip_color = (*primary_rgb, 220)
    _draw_rounded_rectangle(
        draw,
        (20, height - strip_height - 20, width - 20, height - 20),
        radius=int(strip_height * 0.2),
        fill=strip_color,
    )

    # Offer text
    font_size = max(24, int(strip_height * 0.4))
    font = _load_font(cfg.font_family, size=font_size)
    text = cfg.offer_text
    text_color = (*secondary_rgb, 255)
    text_bbox = draw.textbbox((0, 0), text, font=font)
    text_w = text_bbox[2] - text_bbox[0]
    text_h = text_bbox[3] - text_bbox[1]
    text_x = 40
    text_y = height - strip_height - 20 + (strip_height - text_h) // 2
    draw.text((text_x, text_y), text, font=font, fill=text_color)

    # Accent pill
    if cfg.palette_accent:
        accent_rgb = _parse_hex_color(cfg.palette_accent)
        pill_w = min(int(width * 0.28), 420)
        pill_h = min(int(strip_height * 0.6), 72)
        pill_x = width - pill_w - 40
        pill_y = height - strip_height - 20 + (strip_height - pill_h) // 2
        _draw_rounded_rectangle(
            draw,
            (pill_x, pill_y, pill_x + pill_w, pill_y + pill_h),
            radius=pill_h // 2,
            fill=(*accent_rgb, 230),
        )

    # Logo in top-left if provided
    if cfg.logo_png_bytes:
        try:
            logo_img = Image.open(io.BytesIO(cfg.logo_png_bytes)).convert("RGBA")
            max_logo_w = int(width * 0.18)
            max_logo_h = int(height * 0.18)
            logo_img.thumbnail((max_logo_w, max_logo_h))
            logo_x, logo_y = 24, 24
            overlay.alpha_composite(logo_img, dest=(logo_x, logo_y))
        except Exception:
            pass

    composed = Image.alpha_composite(base_img, overlay)
    out = io.BytesIO()
    composed.save(out, format="PNG")
    return out.getvalue()

