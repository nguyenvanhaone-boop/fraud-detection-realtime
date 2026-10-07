export function GET() {
  return Response.json({ apiUrl: process.env.PUBLIC_API_URL || null }, {
    headers: { "Cache-Control": "no-store" },
  });
}
