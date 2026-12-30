#!/usr/bin/env python3
"""Print what visitors did on localhostai.nyc, from the counts shared/steps.js sends.

    python3 scripts/stats.py [--hours 24] [--campaign announce-02] [--test]

Needs a Cloudflare token that can read the coop account's analytics: CLOUDFLARE_API_TOKEN, or the
wrangler login on this machine. Numbers are page loads, not people. Cloudflare keeps 3 months.
"""
import argparse, json, os, re, sys, urllib.error, urllib.request

ACCOUNT = "c2ce5c0b362e73c6248f4e0d46c6c314"
FIELDS = {
    "apply": ["email", "github", "attendance", "x", "building", "series", "share_with_sponsors"],
    "sponsor": ["company", "name", "email", "tier", "scope", "budget", "note"],
}


def token():
    if os.environ.get("CLOUDFLARE_API_TOKEN"):
        return os.environ["CLOUDFLARE_API_TOKEN"]
    for p in ("~/Library/Preferences/.wrangler/config/default.toml", "~/.wrangler/config/default.toml"):
        try:
            return re.search(r'oauth_token\s*=\s*"([^"]+)"', open(os.path.expanduser(p)).read())[1]
        except (OSError, TypeError):
            pass
    sys.exit("No Cloudflare token: set CLOUDFLARE_API_TOKEN or run `wrangler login`.")


def query(sql):
    req = urllib.request.Request(
        f"https://api.cloudflare.com/client/v4/accounts/{ACCOUNT}/analytics_engine/sql", data=sql.encode(),
        headers={"Authorization": "Bearer " + token(), "User-Agent": "localhost-stats"})
    try:
        return json.load(urllib.request.urlopen(req, timeout=30))["data"]
    except urllib.error.HTTPError as e:
        hint = " (sign-in expired? run any wrangler command, then retry)" if e.code in (401, 403) else ""
        sys.exit(f"Cloudflare answered {e.code}{hint}: {e.read().decode()[:300]}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--hours", type=int, default=24)
    ap.add_argument("--campaign", default="", help="only visits from links with this utm_campaign")
    ap.add_argument("--test", action="store_true", help="counts from preview addresses, not the live site")
    a = ap.parse_args()
    if not re.fullmatch(r"[A-Za-z0-9._-]*", a.campaign):
        sys.exit("--campaign takes letters, digits, dot, dash and underscore")
    where = f"timestamp > NOW() - INTERVAL '{a.hours}' HOUR"
    if a.campaign:
        where += f" AND blob5 = '{a.campaign.lower()}'"
    rows = query("SELECT blob1 AS page, blob2 AS step, blob3 AS detail, blob4 AS source, blob5 AS campaign, "
                 f"blob6 AS device, SUM(_sample_interval) AS n FROM localhost_steps WHERE {where} "
                 "GROUP BY page, step, detail, source, campaign, device")
    pre = "test-" if a.test else ""

    def total(page, step, detail=None, by=None):
        out = {}
        for r in rows:
            if r["page"] == pre + page and r["step"] == step and detail in (None, r["detail"]):
                k = r[by] if by else "n"
                out[k] = out.get(k, 0) + int(float(r["n"]))
        return dict(sorted(out.items(), key=lambda i: -i[1])) if by else out.get("n", 0)

    show = lambda d: ", ".join(f"{k or '(none)'} {v}" for k, v in d.items()) or "none"
    print(f"Last {a.hours} hours" + (f", campaign {a.campaign}" if a.campaign else "") + (" (TEST)" if a.test else ""))
    for page in ("home", "apply", "sponsor", "winners", "project", "faq"):
        print(f"\n{page.upper()}  {total(page, 'view')} views")
        print(f"  from      {show(total(page, 'view', by='source'))}")
        print(f"  device    {show(total(page, 'view', by='device'))}")
        print(f"  clicks to {show(total(page, 'go', by='detail'))}")
        if page == "project":
            print(f"  which     {show(total(page, 'view', by='detail'))}")
        if page not in FIELDS:
            continue
        if page == "sponsor":
            print(f"  opened    {show(total(page, 'open', by='detail'))}")
        print(f"  started   {total(page, 'start')}")
        for f in FIELDS[page]:
            print(f"    {f:20}{total(page, 'field', f)}")
        print(f"  pressed send {total(page, 'send')}, went through {total(page, 'done')}")
        print(f"  sent from {show(total(page, 'done', by='source'))}")
        print(f"  errors    {show(total(page, 'error', by='detail'))}")
        if page == "apply":
            print(f"  shared on X {total(page, 'share')}")


if __name__ == "__main__":
    main()
