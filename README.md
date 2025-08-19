## AI-Powered Banner & Video Generator

Edge-first system for generating brand-consistent banners and short ads. Banners use Imagen (stubbed) with PIL overlays; videos composed with FFmpeg and optional Veo (stubbed).

### Quickstart

1) Install dependencies

```bash
pip install -r requirements.txt
```

2) Run the API

```bash
uvicorn api:app --host 0.0.0.0 --port 8000 --reload
```

3) Test endpoints

```bash
curl -X GET http://localhost:8000/healthz | jq
```

### Environment

- `PUBLIC_BASE_URL`: Public base URL prefix for returned asset links. Defaults to `http://localhost:8000/storage`.
- `STORAGE_ROOT`: Absolute path to on-disk storage. Defaults to `/workspace/storage`.
- `DEFAULT_FONT_FAMILY`: Font family fallback used by overlays.
- `GOOGLE_API_KEY`: Optional key for Gemini/Imagen/Veo when wired.

### Cloudflare Worker

`edge_worker.js` expects:

- `EDGE_API_KEY` (optional) to require an edge API key header `x-api-key`.
- `RATELIMIT_KV` (KV Namespace binding) for IP rate limiting.
- `ORIGIN_BASE_URL` pointing to your FastAPI origin.

### Notes

- Imagen 4 and Veo 3 calls are stubbed. Replace `_call_imagen_stub` and `_call_veo_stub` with real Google APIs when available.
- FFmpeg must be installed on the host for video composition.

# banner_generation