// Edition 02 application shared by the homepage and /apply.
import { FORMS_API, LOCAL, REF, step } from "./forms.js";
import { SOURCE, convert } from "./track.js";

// GitHub goes in as https://github.com/<user or path>; X as https://x.com/<handle>, left out when empty.
export function githubUrl(v) {
  const s = v.trim().replace(/^@/, "");
  if (/^[A-Za-z0-9][A-Za-z0-9-]{0,38}$/.test(s)) return "https://github.com/" + s;
  const m = s.match(/^(?:https?:\/\/)?(?:www\.)?github\.com\/([^?#]+)/i);
  const path = m ? m[1].replace(/\/+$/, "") : "";
  return path ? "https://github.com/" + path : null;
}
export function xUrl(v) {
  const s = v.trim().replace(/^@/, "");
  if (/^[A-Za-z0-9_]{1,15}$/.test(s)) return "https://x.com/" + s;
  const m = s.match(/^(?:https?:\/\/)?(?:www\.|mobile\.)?(?:x|twitter)\.com\/@?([A-Za-z0-9_]{1,15})\/?(?:[?#].*)?$/i);
  return m ? "https://x.com/" + m[1] : null;
}
const esc = (x) => String(x).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);

// After an application: the share step. Each applicant's link carries their own code.
export const tweetText = (code) => `Applied to hack at LOCALHOST Edition 02 (Jan 23 · NYC + remote) — open weights, open harnesses, open memory, open hardware. Hack with me: https://localhostai.nyc/apply?ref=${code}`;

export function doneHTML(code) {
  const share = code ? `<p class="lead">Invite a friend to hack with you.</p>
    <p class="tweet">${esc(tweetText(code))}</p>
    <div class="row2"><a class="b pri" href="https://x.com/intent/post?text=${encodeURIComponent(tweetText(code))}" target="_blank" rel="noopener noreferrer">Post on X ↗</a></div>` : "";
  return `<h2 class="done">Packet delivered · Jan 23 · NYC + remote 🗽</h2>
    <p class="lead">We review applications on a rolling basis and email approved hackers a private Luma invite.</p>
    <div class="accel" role="progressbar" aria-label="Future acceleration" aria-valuetext="in progress"><span class="lbl">Future acceleration:</span><div class="bar"><i></i></div><span class="st">in progress</span></div>
    ${share}`;
}

// /apply#email=…&github=…: answers an AI agent filled in for someone (see /llms.txt). They stay in this
// browser until the person presses Apply. The sponsor box is never ticked for them.
function prefill(form, msg) {
  const q = new URLSearchParams(location.hash.slice(1));
  let n = 0;
  for (const k of ["email", "github", "attendance", "x", "building", "series"]) {
    const el = form.elements[k], v = (q.get(k) || "").trim().slice(0, 2000);
    if (!el || !v) continue;
    if (el.tagName === "SELECT" && ![...el.options].some((o) => o.value === v)) continue;
    el.value = v; n++;
  }
  if (!n) return;
  history.replaceState(null, "", location.pathname + location.search);
  msg.textContent = "Filled in for you. Check it, then press Apply.";
}

export function wireApplyForm(form, msg, { scrollTo } = {}) {
  if (REF) form.insertAdjacentHTML("beforeend", `<input type="hidden" name="ref" value="${REF}">`);
  prefill(form, msg);
  // Turnstile is rendered explicitly (api.js?render=explicit): the home page builds its form after
  // api.js may already have scanned the page, so implicit rendering could miss it and no token ever
  // arrived. Cloudflare's always-pass test key on localhost (see forms.js).
  const ts = form.querySelector(".cf-turnstile");
  let widget = null;
  const renderTurnstile = () => {
    if (!ts || widget !== null || !window.turnstile) return;
    widget = window.turnstile.render(ts, {
      sitekey: LOCAL ? "1x00000000000000000000AA" : "0x4AAAAAAFLsrU-_juvQUw02",
      action: ts.dataset.action, theme: ts.dataset.theme || "dark", size: form.clientWidth < 300 ? "compact" : ts.dataset.size || "flexible", appearance: ts.dataset.appearance || "always",
    });
  };
  renderTurnstile();
  if (widget === null) { const t = setInterval(() => { renderTurnstile(); if (widget !== null) clearInterval(t); }, 100); setTimeout(() => clearInterval(t), 30000); }

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const body = Object.fromEntries(new FormData(form));
    for (const k of ["email", "github"]) {
      if (!String(body[k] ?? "").trim()) { step("error", k); msg.textContent = k === "email" ? "Enter an email for your private Luma invite." : "Enter a GitHub username or github.com URL."; form.elements[k]?.focus(); return; }
    }
    body.email = body.email.trim();
    if (!["in-person", "remote", "not-sure"].includes(body.attendance)) {
      step("error", "attendance");
      msg.textContent = "Choose how you plan to join."; form.elements.attendance.focus(); return;
    }
    if (!body.series) delete body.series;
    if (!body.building?.trim()) delete body.building;
    const gh = githubUrl(body.github);
    if (!gh) { step("error", "github"); msg.textContent = "Enter a GitHub username or github.com URL."; form.elements.github?.focus(); return; }
    body.github = gh;
    if (!String(body.x ?? "").trim()) delete body.x;
    else {
      const x = xUrl(body.x);
      if (!x) { step("error", "x"); msg.textContent = "Enter an @handle or x.com URL."; form.elements.x?.focus(); return; }
      body.x = x;
    }
    const btn = form.querySelector("button[type=submit]");
    btn.disabled = true;
    // Turnstile runs invisibly and fills cf-turnstile-response when done. A fast applicant can click
    // before it has: wait for it, and if Cloudflare wants a click (the checkbox appears), say so.
    const token = () => form.querySelector('[name="cf-turnstile-response"]')?.value || "";
    if (!token()) {
      msg.textContent = "checking you're human…";
      for (const t0 = Date.now(); !token() && Date.now() - t0 < 20000; ) await new Promise((r) => setTimeout(r, 250));
      if (!token()) { step("error", "human-check"); msg.textContent = "Complete the Cloudflare check above, then click Apply."; btn.disabled = false; return; }
    }
    body["cf-turnstile-response"] = token();
    msg.textContent = "sending…";
    try {
      const res = await fetch(FORMS_API + "/api/f/localhost-2-hacker", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ ...body, ...SOURCE }) });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) throw new Error(Object.values(data.fieldErrors || {}).join(" ") || data.error || "HTTP " + res.status);
      convert("hacker");
      step("done");
      form.classList.add("sent");
      form.innerHTML = doneHTML(/^[a-z2-7]{8}$/.test(data.ref || "") ? data.ref : "");
      (scrollTo || form).scrollIntoView({ block: "start", behavior: "smooth" });
    } catch (err) {
      step("error", /spam check/i.test(err.message) ? "human-check" : "server");
      msg.textContent = /spam check/i.test(err.message) ? "Complete the Cloudflare check above, then click Apply." : err.message || "Something broke. Try again in a moment.";
      // Always ask for a fresh token: a refused one is spent, and sending it again fails the same way.
      if (widget !== null) window.turnstile?.reset(widget);
      btn.disabled = false;
    }
  });
}
