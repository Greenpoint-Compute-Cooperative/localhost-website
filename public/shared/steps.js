// Counts what people do on a page: views, button clicks, and how far they get in a form.
// No cookie and no visitor id; what someone types is never sent, only which field they filled.
// Loaded by its own <script> tag, never imported by a form, so a blocked counter cannot break one.
import { SOURCE } from "./track.js";

const page = { "/": "home", "/index": "home", "/apply": "apply", "/sponsor": "sponsor", "/winners": "winners", "/faq": "faq" }[
  location.pathname.replace(/\.html$/, "").replace(/(.)\/$/, "$1")] || (/^\/winners\/./.test(location.pathname) ? "project" : "");
const sent = new Set();

function count(step, detail = "") {
  // Once per page load each, except failed sends and clicks on Send.
  const key = step + ":" + detail;
  if (!page || navigator.webdriver || (sent.has(key) && step !== "error" && step !== "send")) return;
  sent.add(key);
  const body = JSON.stringify({
    page, step, detail,
    source: SOURCE.utm_source || SOURCE.referrer || "", campaign: SOURCE.utm_campaign || "",
    device: matchMedia("(max-width: 700px)").matches ? "phone" : "desktop",
  });
  try {
    if (!navigator.sendBeacon?.("/steps", body)) fetch("/steps", { method: "POST", body, keepalive: true }).catch(() => {});
  } catch {}
}

count("view", page === "project" ? location.pathname.split("/")[2].replace(/\.html$/, "") : "");
document.addEventListener("step", (e) => count(...e.detail)); // step() in forms.js: error, done

document.addEventListener("click", (e) => {
  const el = e.target.closest?.("a, button");
  if (!el) return;
  if (el.matches("[data-interest]")) return count("open", el.dataset.tier || "general");
  if (el.matches("form button[type=submit]")) return count("send");
  const to = el.getAttribute("href") || "";
  if (/^\/(apply|sponsor|winners|edition-1|faq)\b/.test(to)) count("go", to.match(/^\/([a-z0-9-]+)/)[1]);
  else if (/x\.com\/intent\/post/.test(to)) count("share", "x");
}, true);

const field = (e) => {
  const el = e.target;
  if (!el.form || !el.name || !["apf", "form"].includes(el.form.id) || el.type === "hidden" || el.name === "field_hp") return;
  count("start");
  if (e.type === "change" && String(el.value).trim()) count("field", el.name);
};
document.addEventListener("input", field, true);
document.addEventListener("change", field, true);
// The browser refused to send because a required field is empty or malformed.
document.addEventListener("invalid", (e) => { if (e.target.name) count("error", e.target.name); }, true);
