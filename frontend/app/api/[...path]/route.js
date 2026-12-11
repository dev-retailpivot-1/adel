import { NextResponse } from "next/server";

/**
 * Proxy same-origin: el navegador solo habla con el frontend (:3000) y aquí
 * reenviamos la petición al backend (:8000), conservando la cookie de sesión.
 * Uso: /api/<ruta-del-backend>.
 */
const BACKEND = process.env.API_URL || "http://backend:8000";

async function proxy(request, { params }, method) {
  const path = (params?.path || []).join("/");
  const url = `${BACKEND}/api/${path}${request.nextUrl.search}`;

  const headers = new Headers();
  const contentType = request.headers.get("content-type");
  if (contentType) headers.set("content-type", contentType);
  const cookie = request.headers.get("cookie");
  if (cookie) headers.set("cookie", cookie);
  const accept = request.headers.get("accept");
  if (accept) headers.set("accept", accept);

  let body;
  if (method !== "GET" && method !== "HEAD") {
    body = await request.text();
  }

  let upstream;
  try {
    upstream = await fetch(url, { method, headers, body, redirect: "manual" });
  } catch (err) {
    return NextResponse.json({ detail: `Backend no disponible: ${err.message}` }, { status: 502 });
  }

  const text = await upstream.text();
  const response = new NextResponse(text, { status: upstream.status });
  const setCookie = upstream.headers.get("set-cookie");
  if (setCookie) response.headers.set("set-cookie", setCookie);
  const resType = upstream.headers.get("content-type");
  if (resType) response.headers.set("content-type", resType);
  return response;
}

export async function GET(request, ctx) {
  return proxy(request, ctx, "GET");
}
export async function POST(request, ctx) {
  return proxy(request, ctx, "POST");
}
export async function PATCH(request, ctx) {
  return proxy(request, ctx, "PATCH");
}
export async function PUT(request, ctx) {
  return proxy(request, ctx, "PUT");
}
export async function DELETE(request, ctx) {
  return proxy(request, ctx, "DELETE");
}
