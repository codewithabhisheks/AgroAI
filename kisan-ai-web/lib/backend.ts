const backendUrl = (
  process.env.KISAN_API_URL ?? "http://127.0.0.1:5000"
).replace(/\/$/, "");

export async function forwardBackendRequest(
  request: Request,
  endpoint: string,
  method: "GET" | "POST",
) {
  const headers = new Headers();
  const cookie = request.headers.get("cookie");
  const contentType = request.headers.get("content-type");

  if (cookie) headers.set("cookie", cookie);
  if (contentType) headers.set("content-type", contentType);

  try {
    const upstream = await fetch(`${backendUrl}${endpoint}`, {
      method,
      headers,
      body: method === "POST" ? await request.arrayBuffer() : undefined,
      cache: "no-store",
    });
    const responseHeaders = new Headers({
      "content-type":
        upstream.headers.get("content-type") ?? "application/json",
      "cache-control": "no-store",
    });
    const setCookie = upstream.headers.get("set-cookie");
    if (setCookie) responseHeaders.set("set-cookie", setCookie);

    return new Response(await upstream.arrayBuffer(), {
      status: upstream.status,
      headers: responseHeaders,
    });
  } catch (error) {
    console.error(`Backend request failed for ${endpoint}`, error);
    return Response.json(
      {
        success: false,
        error: "Cannot connect to AgroCare. Check that the backend is running.",
      },
      { status: 503 },
    );
  }
}
