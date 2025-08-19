export default {
  async fetch(request, env, ctx) {
    const url = new URL(request.url);

    // Basic health endpoint at the edge
    if (url.pathname === "/healthz") {
      return new Response(JSON.stringify({ ok: true, edge: true }), {
        headers: { "content-type": "application/json" },
      });
    }

    // Enforce API key if configured
    const requiredKey = env.EDGE_API_KEY;
    if (requiredKey) {
      const provided = request.headers.get("x-api-key");
      if (!provided || provided !== requiredKey) {
        return new Response(JSON.stringify({ error: "unauthorized" }), {
          status: 401,
          headers: { "content-type": "application/json" },
        });
      }
    }

    // Rate limit using KV if bound, simple token bucket per IP
    const clientIp = request.headers.get("cf-connecting-ip") || "anonymous";
    if (env.RATELIMIT_KV) {
      const bucketKey = `bucket:${clientIp}`;
      const now = Date.now();
      const windowMs = 60_000; // 1 minute
      const maxTokens = 60; // 60 req/min

      const current = (await env.RATELIMIT_KV.get(bucketKey, { type: "json" })) || {
        tokens: maxTokens,
        last: now,
      };

      const delta = now - current.last;
      const refill = Math.floor((delta / windowMs) * maxTokens);
      let tokens = Math.min(maxTokens, current.tokens + Math.max(refill, 0));
      if (tokens <= 0) {
        return new Response(JSON.stringify({ error: "rate_limited" }), {
          status: 429,
          headers: { "content-type": "application/json" },
        });
      }

      tokens -= 1;
      await env.RATELIMIT_KV.put(bucketKey, JSON.stringify({ tokens, last: now }), {
        expirationTtl: 120,
      });
    }

    // Proxy to origin API with edge cache for GETs
    const origin = env.ORIGIN_BASE_URL || "http://localhost:8000";
    const originUrl = new URL(origin);
    const upstreamUrl = new URL(url.pathname + url.search, originUrl);

    const cache = caches.default;
    if (request.method === "GET") {
      const cached = await cache.match(upstreamUrl.toString());
      if (cached) return cached;
    }

    const upstreamReq = new Request(upstreamUrl.toString(), request);
    const resp = await fetch(upstreamReq);

    if (request.method === "GET" && resp.ok) {
      const cacheResp = new Response(resp.body, resp);
      cacheResp.headers.set("cache-control", "public, max-age=300");
      ctx.waitUntil(cache.put(upstreamUrl.toString(), cacheResp.clone()));
      return cacheResp;
    }

    return resp;
  },
};

