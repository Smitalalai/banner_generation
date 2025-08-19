import asyncio
import base64
import io
import os
import time
from typing import List, Optional, Tuple

import httpx
from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, HttpUrl

from utils.overlay import (
    BrandOverlayConfig,
    apply_brand_overlays_to_image,
)
from utils.video import (
    FfmpegAvailabilityError,
    compose_short_ad_video,
)
from config import Settings, get_settings


app = FastAPI(title="AI Banner & Video Generator", version="0.1.0")

# Static files mount for generated assets
_settings = get_settings()
app.mount("/storage", StaticFiles(directory=_settings.storage_root), name="storage")


class BannerVariant(BaseModel):
    width: int
    height: int


class Palette(BaseModel):
    primary: str = Field("#111111")
    secondary: str = Field("#FFFFFF")
    accent: Optional[str] = Field(None)


class BannerRequest(BaseModel):
    brand_id: str
    product_image_urls: List[HttpUrl]
    offer_text: str
    theme: Optional[str] = Field(None, description="e.g., 'summer sale', 'holiday', 'minimal'...")
    palette: Optional[Palette] = None
    logo_url: Optional[HttpUrl] = None
    font_family: Optional[str] = Field(None, description="Preferred font family name")
    variants: List[BannerVariant] = Field(
        default_factory=lambda: [
            BannerVariant(width=1080, height=1080),
            BannerVariant(width=1920, height=1080),
            BannerVariant(width=1080, height=1920),
        ]
    )
    num_generations: int = Field(1, ge=1, le=6)


class BannerResponseAsset(BaseModel):
    url: HttpUrl
    width: int
    height: int


class BannerResponse(BaseModel):
    assets: List[BannerResponseAsset]
    cache_key: str


class VideoRequest(BaseModel):
    brand_id: str
    product_image_urls: List[HttpUrl]
    offer_text: str
    theme: Optional[str] = None
    palette: Optional[Palette] = None
    logo_url: Optional[HttpUrl] = None
    font_family: Optional[str] = None
    aspect_ratio: str = Field("16:9")
    duration_seconds: int = Field(10, ge=3, le=60)
    voiceover_script: Optional[str] = None
    music_track_url: Optional[HttpUrl] = None


class VideoResponse(BaseModel):
    url: HttpUrl
    cache_key: str


def _ensure_storage_dir(path: str) -> None:
    os.makedirs(path, exist_ok=True)


async def _download_bytes(client: httpx.AsyncClient, url: str) -> bytes:
    resp = await client.get(url, timeout=60)
    resp.raise_for_status()
    return resp.content


def _generate_cache_key(prefix: str, parts: List[str]) -> str:
    joined = "|".join(parts)
    digest = base64.urlsafe_b64encode(joined.encode()).decode().rstrip("=")
    return f"{prefix}:{digest}"


async def _call_imagen_stub(prompt: str, size: Tuple[int, int]) -> bytes:
    # Placeholder for Imagen 4 generation via Gemini API.
    # Replace with real API call when credentials and endpoints are available.
    # For now, return a 1x1 transparent PNG to keep flow functional.
    from PIL import Image

    image = Image.new("RGBA", size, (255, 255, 255, 0))
    buf = io.BytesIO()
    image.save(buf, format="PNG")
    return buf.getvalue()


async def _call_veo_stub(script: str, aspect_ratio: str, duration: int) -> bytes:
    # Placeholder for Veo 3 video generation. Returns empty bytes; downstream
    # composition will create an actual video using ffmpeg and provided assets.
    return b""


@app.get("/healthz")
async def healthz() -> JSONResponse:
    return JSONResponse({"ok": True, "ts": int(time.time())})


@app.post("/v1/banners", response_model=BannerResponse)
async def create_banners(req: BannerRequest) -> BannerResponse:
    settings: Settings = get_settings()

    cache_key = _generate_cache_key(
        "banner",
        [
            req.brand_id,
            req.offer_text,
            req.theme or "",
            ",".join([str(v.width) + "x" + str(v.height) for v in req.variants]),
            str(req.num_generations),
        ],
    )

    storage_dir = os.path.join(settings.storage_root, req.brand_id, cache_key)
    _ensure_storage_dir(storage_dir)

    async with httpx.AsyncClient() as client:
        # Download assets needed for overlays
        logo_bytes: Optional[bytes] = None
        if req.logo_url:
            logo_bytes = await _download_bytes(client, str(req.logo_url))

        # For each variant and generation, call imagen (stub), apply overlays, store
        outputs: List[BannerResponseAsset] = []
        for variant in req.variants:
            for generation_index in range(req.num_generations):
                prompt = (
                    f"Branded e-commerce banner for {req.theme or 'generic'} theme. "
                    f"Offer: {req.offer_text}. Harmonize with palette and clean layout."
                )
                base_image_png: bytes = await _call_imagen_stub(
                    prompt, (variant.width, variant.height)
                )

                overlay_cfg = BrandOverlayConfig(
                    offer_text=req.offer_text,
                    palette_primary=(req.palette.primary if req.palette else "#111111"),
                    palette_secondary=(req.palette.secondary if req.palette else "#FFFFFF"),
                    palette_accent=(req.palette.accent if req.palette and req.palette.accent else None),
                    logo_png_bytes=logo_bytes,
                    font_family=req.font_family or settings.default_font_family,
                )

                final_png: bytes = apply_brand_overlays_to_image(
                    base_image_png, overlay_cfg
                )

                file_name = f"banner_{variant.width}x{variant.height}_g{generation_index+1}.png"
                file_path = os.path.join(storage_dir, file_name)
                with open(file_path, "wb") as f:
                    f.write(final_png)

                url = settings.public_base_url.rstrip("/") + file_path.replace(
                    settings.storage_root, ""
                )
                outputs.append(
                    BannerResponseAsset(
                        url=url, width=variant.width, height=variant.height
                    )
                )

    return BannerResponse(assets=outputs, cache_key=cache_key)


@app.post("/v1/videos", response_model=VideoResponse)
async def create_video(req: VideoRequest) -> VideoResponse:
    settings: Settings = get_settings()

    cache_key = _generate_cache_key(
        "video",
        [
            req.brand_id,
            req.offer_text,
            req.theme or "",
            req.aspect_ratio,
            str(req.duration_seconds),
        ],
    )

    storage_dir = os.path.join(settings.storage_root, req.brand_id, cache_key)
    _ensure_storage_dir(storage_dir)

    async with httpx.AsyncClient() as client:
        # Gather product images
        product_images: List[bytes] = []
        for url in req.product_image_urls:
            product_images.append(await _download_bytes(client, str(url)))

        # Optional: call Veo for animation base (stubbed)
        _ = await _call_veo_stub(
            script=req.voiceover_script or req.offer_text,
            aspect_ratio=req.aspect_ratio,
            duration=req.duration_seconds,
        )

        # Create a composed video using ffmpeg from product images
        output_mp4_path = os.path.join(storage_dir, "ad.mp4")
        try:
            await compose_short_ad_video(
                image_bytes_list=product_images,
                offer_text=req.offer_text,
                aspect_ratio=req.aspect_ratio,
                duration_seconds=req.duration_seconds,
                output_path=output_mp4_path,
            )
        except FfmpegAvailabilityError as e:
            raise HTTPException(status_code=500, detail=str(e))

        url = settings.public_base_url.rstrip("/") + output_mp4_path.replace(
            settings.storage_root, ""
        )

    return VideoResponse(url=url, cache_key=cache_key)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "api:app",
        host="0.0.0.0",
        port=int(os.getenv("PORT", "8000")),
        reload=os.getenv("RELOAD", "false").lower() == "true",
    )

