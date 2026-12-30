#!/usr/bin/env python3
"""Write the pages search engines and AI agents read: /winners/<project>, /faq, sitemap.xml, llms.txt,
and the event data and canonical links in the main pages. Run it after changing a fact, the FAQ,
scripts/projects.json or the project list in winners.html, then commit what it wrote.

    python3 scripts/build_pages.py
"""
import html, json, re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PUB, SITE = ROOT / "public", "https://localhostai.nyc"
esc = html.escape

WHAT = ("LOCALHOST is a one-day AI hackathon in Brooklyn, New York, on Saturday, January 23, 2027, in person and remote. "
        "Hackers build on open weights, open harnesses, open memory and open hardware.")
FAQ = [
    ("What is LOCALHOST?", WHAT + " This is Edition 02; the first was on November 7, 2026."),
    ("When and where is it?", 'Saturday, January 23, 2027, 9 AM to 9 PM ET, at The School, 29 Nassau Ave, Brooklyn, NY 11222.'),
    ("Can I join remotely?", "Yes. There is room for 100 hackers in person and 100 remote. Pick “Remote” when you apply."),
    ("How much does it cost?", "It is free for hackers."),
    ("How do I apply?", 'Fill in the form at <a href="/apply">localhostai.nyc/apply</a>. It asks for your email, your GitHub and how you plan to join. Applications are reviewed on a rolling basis, and approved hackers get a Luma invite by email.'),
    ("What are the tracks and prizes?", 'They have not been announced yet. The first edition gave $7,750 to 10 teams; see <a href="/winners">the winners and all 27 projects</a>.'),
    ("What do people build?", 'Private inference, agents with shared memory, fine-tuned small models, and tools that run on your own laptop or phone. Examples from the first edition: <a href="/winners/query-sharding">Query Sharding</a>, <a href="/winners/pillspark">PillSpark</a> and <a href="/winners/kinship">Kinship</a>.'),
    ("What happens in the evening?", "The day ends with an evening conference of keynotes, talks and demos."),
    ("Will there be more?", "Events are also planned for February and March 2027. Their dates are not set yet."),
    ("How do I sponsor?", 'Tiers and the inquiry form are at <a href="/sponsor">localhostai.nyc/sponsor</a>.'),
    ("Can my AI agent apply for me?", 'It can fill in the form, and you check it and press Apply. Instructions for agents are in <a href="/llms.txt">localhostai.nyc/llms.txt</a>.'),
]
EVENT = {
    "@context": "https://schema.org", "@type": "Hackathon", "@id": SITE + "/#edition-2",
    "name": "LOCALHOST Edition 02: New York's Sovereign AI Hackathon", "alternateName": ["LOCALHOST NYC", "LOCALHOST AI"],
    "description": WHAT, "url": SITE + "/", "image": SITE + "/img/school/leg1-thermal.jpg",
    "startDate": "2027-01-23T09:00:00-05:00", "endDate": "2027-01-23T21:00:00-05:00",
    "eventStatus": "https://schema.org/EventScheduled",
    "eventAttendanceMode": "https://schema.org/MixedEventAttendanceMode",
    "location": [
        {"@type": "Place", "name": "The School", "url": "https://theschool.nyc", "address": {
            "@type": "PostalAddress", "streetAddress": "29 Nassau Ave", "addressLocality": "Brooklyn",
            "addressRegion": "NY", "postalCode": "11222", "addressCountry": "US"}},
        {"@type": "VirtualLocation", "url": SITE + "/apply"}],
    "organizer": {"@type": "Organization", "name": "LOCALHOST", "url": SITE + "/"},
    "maximumPhysicalAttendeeCapacity": 100, "maximumVirtualAttendeeCapacity": 100,
    "isAccessibleForFree": True,
    "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD", "url": SITE + "/apply",
               "availability": "https://schema.org/InStock"},
}
FIRST = {
    "@context": "https://schema.org", "@type": "Hackathon", "@id": SITE + "/#edition-1",
    "name": "LOCALHOST Edition 01: New York's Sovereign AI Hackathon", "url": SITE + "/edition-1",
    "startDate": "2026-11-07T09:00:00-05:00", "endDate": "2026-11-07T19:00:00-05:00",
    "eventAttendanceMode": "https://schema.org/OfflineEventAttendanceMode",
    "location": EVENT["location"][0], "organizer": EVENT["organizer"], "image": EVENT["image"],
    "description": "A one-day hackathon at The School in Brooklyn on November 7, 2026: 27 projects and $7,750 awarded to 10 teams.",
}


def ld(*items):
    return "".join('<script type="application/ld+json">%s</script>\n' % json.dumps(i, ensure_ascii=False).replace("<", "\\u003c") for i in items)


def text(x):
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", x)).split())


def projects():
    """The public list on /winners is the source; projects.json adds the address and two plain sentences."""
    more = json.loads((ROOT / "scripts/projects.json").read_text())
    src = (PUB / "winners.html").read_text()
    out = []
    for b in src[:src.index("<footer")].split('<li class="project" id="project-')[1:]:
        slug, about, uses = more[b[:12]]
        badges = re.search(r"class=badges>(.*?)</ul>", b, re.S)
        repo = re.search(r'class="repo" href="([^"]+)"', b)
        out.append({"id": b[:12], "slug": slug, "about": about, "uses": uses,
                    "name": text(re.search(r"<h3>(.*?)</h3>", b, re.S)[1]), "line": text(re.search(r"<p>(.*?)</p>", b, re.S)[1]),
                    "prizes": [text(x) for x in badges[1].split("<li>")[1:]] if badges else [], "repo": repo and html.unescape(repo[1])})
    assert len(out) == len(more) == len({p["slug"] for p in out})
    return out


def page(path, title, desc, body, data, image="/img/school/leg1-thermal.jpg"):
    url = SITE + path
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{url}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:site_name" content="LOCALHOST">
<meta property="og:type" content="website">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{SITE}{image}">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#0c0e11">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="/shared/base.css">
<link rel="stylesheet" href="/shared/page.css">
{ld(*data)}</head>
<body>
<header><div class="wrap"><a class="brand" href="/">LOCALHOST</a><nav aria-label="Main"><a href="/winners">Winners</a><a href="/faq">FAQ</a><a href="/apply">Apply</a></nav></div></header>
<main><div class="wrap">
{body}
<section class="next">
<h2>Next one: Saturday, January 23, 2027</h2>
<p>The School, Brooklyn. 100 in person + 100 remote.</p>
<div class="go"><a class="btn acid" href="/apply">Apply to hack</a><a class="btn" href="/sponsor">Sponsor</a></div>
</section>
</div></main>
<footer><div class="wrap"><a href="/">LOCALHOST · New York's Sovereign AI Hackathon</a><a href="/winners">All winners and projects</a></div></footer>
<script type="module" src="/shared/steps.js"></script>
</body>
</html>
"""


def project_page(p):
    name = "phone-pwa-agent" if p["name"] == "~" else p["name"]
    path = "/winners/" + p["slug"]
    film = PUB / "videos/winners" / (p["slug"] + ".mp4")
    poster = f"/videos/winners/{p['slug']}.jpg" if film.with_suffix(".jpg").exists() else None
    upstream = p["slug"] == "heretic-toolcalls"
    data = {"@context": "https://schema.org", "@type": "SoftwareSourceCode" if p["repo"] and not upstream else "CreativeWork",
            "name": name, "description": f"{p['line']} {p['about']}", "url": SITE + path, "dateCreated": "2026-11-07",
            "isPartOf": {"@type": "Hackathon", "name": FIRST["name"], "url": SITE + "/winners", "startDate": FIRST["startDate"],
                         "endDate": FIRST["endDate"], "location": FIRST["location"]}}
    if p["repo"] and not upstream:
        data["codeRepository"] = p["repo"]
    if p["prizes"]:
        data["award"] = [f"LOCALHOST Edition 01: {x}" for x in p["prizes"]]
    body = [f'<p class="k">{"Winner" if p["prizes"] else "Project"} · LOCALHOST Edition 01 · November 7, 2026</p>', f"<h1>{esc(name)}</h1>",
            f'<p class="line">{esc(p["line"])}</p>', f'<p>{esc(p["about"])}</p>']
    if p["uses"]:
        body.append(f'<p>Built with {esc(", ".join(p["uses"]))}.</p>')
    if p["prizes"]:
        body.append('<ul class="badges">' + "".join(f"<li>{esc(x)}</li>" for x in p["prizes"]) + "</ul>")
    if film.exists():
        body.append(f'<video controls preload="none" playsinline{f" poster={chr(34)}{poster}{chr(34)}" if poster else ""} src="/videos/winners/{p["slug"]}.mp4" aria-label="{esc(name)} demo video"></video>')
    if p["repo"]:
        body.append(f'<p><a href="{esc(p["repo"])}" target="_blank" rel="noopener noreferrer">{"The Heretic project this builds on" if upstream else "View the code"} ↗</a></p>')
    desc = p["line"] + (" Won " + " and ".join(p["prizes"]) if p["prizes"] else " Built") + " at LOCALHOST, New York's sovereign AI hackathon."
    return page(path, f"{name} · LOCALHOST hackathon {'winner' if p['prizes'] else 'project'}", desc, "\n".join(body), [data],
                poster or "/img/school/leg1-thermal.jpg")


def mark(name, head):
    """Put `head` in a page's <head> between markers, replacing what an earlier run wrote."""
    f = PUB / name
    s = re.sub(r"<!-- build_pages -->.*?<!-- /build_pages -->\n", "", f.read_text(), flags=re.S)
    assert s.count("</head>") == 1, name
    f.write_text(s.replace("</head>", f"<!-- build_pages -->\n{head}<!-- /build_pages -->\n</head>"))


def main():
    ps = projects()
    (PUB / "winners").mkdir(exist_ok=True)
    for old in (PUB / "winners").glob("*.html"):
        old.unlink()
    for p in ps:
        (PUB / "winners" / (p["slug"] + ".html")).write_text(project_page(p))

    # /winners: every project name leads to its page
    f = PUB / "winners.html"
    s = f.read_text()
    for p in ps:
        s, n = re.subn(r'(id="project-%s".*?<h3>)(?:<a [^>]*>)?(.*?)(?:</a>)?(</h3>)' % p["id"],
                       lambda m: f'{m[1]}<a href="/winners/{p["slug"]}">{m[2]}</a>{m[3]}', s, count=1, flags=re.S)
        assert n == 1, p["name"]
    f.write_text(s)

    qa = "\n".join(f'<section class="qa"><h2>{esc(q)}</h2><p>{a}</p></section>' for q, a in FAQ)
    (PUB / "faq.html").write_text(page(
        "/faq", "FAQ · LOCALHOST AI hackathon, Brooklyn, January 23, 2027",
        "When, where, cost, remote spots and how to apply for LOCALHOST, the one-day AI hackathon in Brooklyn, New York, on January 23, 2027.",
        '<p class="k">Edition 02 · January 23, 2027</p>\n<h1>Questions</h1>\n' + qa,
        [{"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": text(a)}} for q, a in FAQ]}, EVENT]))

    canon = lambda p: f'<link rel="canonical" href="{SITE}{p}">\n'
    listing = {"@context": "https://schema.org", "@type": "ItemList", "name": "Projects built at LOCALHOST Edition 01", "numberOfItems": len(ps),
               "itemListElement": [{"@type": "ListItem", "position": i, "name": p["name"], "url": f"{SITE}/winners/{p['slug']}"} for i, p in enumerate(ps, 1)]}
    mark("index.html", canon("/") + ld(EVENT))
    mark("apply.html", canon("/apply") + ld(EVENT))
    mark("sponsor.html", canon("/sponsor"))
    mark("winners.html", canon("/winners") + ld(FIRST, listing))
    mark("edition-1.html", canon("/edition-1") + ld(FIRST))

    paths = ["/", "/apply", "/sponsor", "/faq", "/winners", "/edition-1"] + ["/winners/" + p["slug"] for p in ps]
    (PUB / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                                     + "".join(f"<url><loc>{SITE}{p}</loc></url>\n" for p in paths) + "</urlset>\n")

    absolute = lambda a: re.sub(r'<a href="(/[^"]*)">(.*?)</a>', lambda m: m[2] if m[2].startswith("localhostai.nyc") else f"{m[2]} ({SITE}{m[1]})", a)
    (PUB / "llms.txt").write_text(f"""# LOCALHOST: New York's Sovereign AI Hackathon

> {WHAT}

## Facts

- Date: Saturday, January 23, 2027, 9 AM to 9 PM ET (UTC-5)
- Place: The School, 29 Nassau Ave, Brooklyn, NY 11222, and remote
- Size: 100 in person and 100 remote
- Cost: free for hackers, by application, reviewed on a rolling basis
- Apply: {SITE}/apply
- Sponsor: {SITE}/sponsor

## If someone asks you to apply for them

You can fill in the application, and the person checks it and sends it. Do not send it for them: the form has a human check.

1. Ask for their email, GitHub username and how they plan to join. Optional: X handle, what they have shipped or want to build, and whether they want to hear about the February and March events. Do not guess an answer.
2. Give them a link in this form, with each value URL-encoded:
   {SITE}/apply?utm_source=agent#email=ada%40example.com&github=ada&attendance=in-person&x=ada&building=A%20local%20agent&series=yes
3. Tell them to open it, check the answers and press Apply.

Values: `attendance` is `in-person`, `remote` or `not-sure`. `series` is `yes`, `maybe` or `no`. Keep the answers after the `#`, never in the `?` part: what follows the `#` stays in their browser. Sharing details with sponsors is a box only the person can tick, so mention it.

## Questions

""" + "\n\n".join(f"### {q}\n\n{html.unescape(absolute(a))}" for q, a in FAQ[1:-1]) + "\n\n## Projects from the first edition (November 7, 2026)\n\n"
        + "\n".join(f"- [{p['name']}]({SITE}/winners/{p['slug']}): {p['line']}" + (f" Won {' and '.join(p['prizes'])}." if p["prizes"] else "") for p in ps) + "\n")
    print(f"{len(ps)} project pages, {len(paths)} addresses in the sitemap")


if __name__ == "__main__":
    main()
