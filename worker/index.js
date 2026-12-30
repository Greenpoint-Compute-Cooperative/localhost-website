// The site is static files; this only answers POST /steps, the visit counts sent by
// public/shared/steps.js. Each count is one row in Workers Analytics Engine: page, step, detail,
// source, campaign and phone/desktop. No cookie, visitor id, IP address or form answer is kept.
const PAGES = ["home", "apply", "sponsor", "winners", "project", "faq"];
const STEPS = ["view", "go", "open", "start", "field", "send", "error", "done", "share"];
const word = (v) => (typeof v === "string" && /^[a-z0-9][a-z0-9._-]{0,39}$/i.test(v) ? v.toLowerCase() : "");
const LIVE = ["localhostai.nyc", "www.localhostai.nyc"];

export function row(d, host) {
  if (!d || !PAGES.includes(d.page) || !STEPS.includes(d.step)) return null;
  const page = LIVE.includes(host) ? d.page : "test-" + d.page; // previews never mix with real counts
  return {
    indexes: [page],
    blobs: [page, d.step, word(d.detail), word(d.source) || "direct", word(d.campaign), d.device === "phone" ? "phone" : "desktop"],
    doubles: [1],
  };
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    if (url.pathname !== "/steps") return env.ASSETS.fetch(request);
    if (request.method !== "POST") return new Response(null, { status: 405, headers: { Allow: "POST" } });
    if (request.headers.get("Origin") !== url.origin) return new Response(null, { status: 403 });
    if (!(Number(request.headers.get("Content-Length")) <= 400)) return new Response(null, { status: 413 });
    let r = null;
    try {
      r = row(JSON.parse(await request.text()), url.hostname);
    } catch {}
    if (!r) return new Response(null, { status: 400 });
    try {
      env.STEPS?.writeDataPoint(r);
    } catch (e) {
      console.error("steps", e.message);
    }
    return new Response(null, { status: 204 });
  },
};
