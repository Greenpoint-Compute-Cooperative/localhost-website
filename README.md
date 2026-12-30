# localhost-website

Site for LOCALHOST: New York's Sovereign AI Hackathon, at The School, NYC.

Static files in `public/`, no build step. A small Worker (`worker/index.js`) answers one address, `/steps`.

- Run locally: `python3 -m http.server 8731 --directory public`
- Deploy: automatic. Every push or merge to `main` runs `.github/workflows/deploy.yml` (`wrangler deploy`, Worker with static assets in the Greenpoint Compute Cooperative Cloudflare account) -> https://localhost-website.gpcc.workers.dev. Re-run by hand from the Actions tab (Deploy to Cloudflare, Run workflow). The token is `CLOUDFLARE_API_TOKEN` in the repo's `production` environment (main only).

Fonts: Departure Mono and IBM Plex Mono, both SIL Open Font License (see `public/fonts/`).

## Visit counts

`public/shared/steps.js` counts page views, button clicks and how far people get in the two forms, and posts them to `/steps`, which writes them to the Cloudflare Analytics Engine dataset `localhost_steps`. No cookies, visitor ids, IP addresses or form answers are kept, only the name of the field that was filled. Read them with:

    python3 scripts/stats.py --hours 24

Numbers are page loads, not people, and each click or field counts once per load. Counts from preview addresses are kept apart (`--test`).

## Search engines and AI agents

`python3 scripts/build_pages.py` writes `/faq`, a page per project (`/winners/<project>`), `sitemap.xml`, `llms.txt`, and the event data and canonical link in the main pages. The date, place, cost and FAQ live at the top of that file. Run it after changing them, and commit what it wrote. `/apply#email=…&github=…` opens the form with answers already filled in; the person still presses Apply.

`public/61bb12af17c7616d22bdc8f62e3b5ac7.txt` proves to Bing's IndexNow that we own the site. It is public by design; keep it.
