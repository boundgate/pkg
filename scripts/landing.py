#!/usr/bin/env python3
"""Generate the landing page (index.html) of the package repository site, and
robots.txt and sitemap.xml, which list only the landing page.

Usage: landing.py <site-dir>
Reads channels.json, keys/ and fingerprints/ from the working directory.
Only the "latest" channels are listed on the page.
"""

import html
import json
import os
import re
import sys
import time

REPO = "https://github.com/boundgate/pkg"
DOCS = "https://docs.boundgate.org/"
SITE = "https://pkg.boundgate.org/"
# Umami Cloud visitor statistics, cookieless; one website for boundgate.org,
# docs.boundgate.org and pkg.boundgate.org (https://boundgate.org/privacy/)
ANALYTICS = ('<script defer src="https://cloud.umami.is/script.js" '
             'data-website-id="aea9f0e9-55da-4c23-a4ff-88703d5316cd" '
             'data-domains="boundgate.org,docs.boundgate.org,pkg.boundgate.org" '
             'data-exclude-search="true" data-do-not-track="true"></script>')
DESCRIPTION = ("Signed package repository of Boundgate, the free and open source "
               "next-generation firewall: repository configuration, public keys and "
               "fingerprints.")


def fingerprint(path):
    with open(path) as fh:
        m = re.search(r'fingerprint:\s*"([0-9a-f]+)"', fh.read())
    return m.group(1) if m else ""


def key_date(key_id):
    m = re.search(r"\.(\d{4})(\d{2})(\d{2})$", key_id)
    return f"{m.group(1)}-{m.group(2)}-{m.group(3)}" if m else ""


def main():
    out = sys.argv[1]
    e = html.escape
    with open("channels.json") as fh:
        channels = [c for c in json.load(fh)["channels"] if c["channel"] == "latest"]

    keys = []
    for state in ("trusted", "revoked"):
        d = os.path.join("fingerprints", "Boundgate", state)
        for name in sorted(os.listdir(d)) if os.path.isdir(d) else []:
            if name.startswith("pkg.boundgate.org."):
                keys.append((state, name, fingerprint(os.path.join(d, name))))
    trusted = [k for k in keys if k[0] == "trusted"]
    revoked = [k for k in keys if k[0] == "revoked"]

    files = []
    for root, _, names in os.walk(os.path.join(out, "keys")):
        for n in names:
            if n == "README":
                continue
            rel = os.path.relpath(os.path.join(root, n), out)
            files.append(rel.replace(os.sep, "/"))
    files.sort()

    def file_desc(f):
        if f.endswith(".pub"):
            return "Public key (PEM)"
        if "/trusted/" in f:
            return "Fingerprint file, trusted"
        if "/revoked/" in f:
            return "Fingerprint file, revoked"
        if f.endswith(".conf.sample"):
            return "Repository configuration (reference only)"
        return ""

    p = []
    p.append("""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Boundgate package repository</title>
<meta name="description" content="%s">
<link rel="canonical" href="%s">
<link rel="stylesheet" href="style.css">
%s
</head>
<body>
<header><div class="bar">
<span class="name">Boundgate</span><span>Package repository</span>
<nav><a href="%s" data-umami-event="docs-click">Documentation</a><a href="%s" data-umami-event="github-click">GitHub</a></nav>
</div></header>
<main>
<h1>Boundgate package repository</h1>
<p class="lead">The signed pkg(8) repository from which Boundgate firewalls install and update
Boundgate's own packages. Firewalls use it automatically; there is nothing to download here by hand.</p>
""" % (e(DESCRIPTION), SITE, ANALYTICS, DOCS, REPO))

    p.append("<h2>Signing key</h2>")
    p.append("<p>Every repository catalogue is signed. Firewalls accept a catalogue only if the sha256 "
             "fingerprint of its signing key is in their <code>trusted</code> fingerprint list.</p>")
    for _, name, fp in trusted:
        p.append('<div class="key"><span class="id">%s</span><span class="label">current</span>'
                 '<span class="fp mono">sha256 %s</span>'
                 '<span class="note">Created %s. RSA 4096. '
                 '<a href="keys/%s.pub" data-umami-event="fingerprint-view">Public key</a> &middot; '
                 '<a href="keys/fingerprints/Boundgate/trusted/%s" data-umami-event="fingerprint-view">'
                 'Fingerprint file</a></span></div>'
                 % (e(name), e(fp), e(key_date(name)), e(name), e(name)))
    p.append('<p class="note">Key files never change. A new key gets a new dated file; during a '
             'rotation the previous key\'s fingerprint moves to <code>revoked</code>.</p>')
    if revoked:
        p.append("<p>Revoked keys:</p><ul>")
        for _, name, fp in revoked:
            p.append('<li><span class="mono">%s</span> <span class="note mono">sha256 %s</span></li>'
                     % (e(name), e(fp)))
        p.append("</ul>")
    p.append("<p>Check a downloaded public key with <code>sha256 -q pkg.boundgate.org.&lt;date&gt;.pub</code>.</p>")

    p.append("<h2>Repositories</h2>")
    p.append("<p>Path: <code>https://pkg.boundgate.org/${ABI}/&lt;series&gt;/latest</code>; "
             "pkg expands <code>${ABI}</code> to the firewall's ABI.</p>")
    if channels:
        p.append("<table><tr><th>ABI</th><th>Series</th><th>Path</th></tr>")
        for c in channels:
            path = "%s/%s/%s/" % (c["abi"], c["series"], c["channel"])
            p.append("<tr><td class='mono'>%s</td><td>%s</td><td class='mono'>/%s</td></tr>"
                     % (e(c["abi"]), e(c["series"]), e(path)))
        p.append("</table>")

    p.append("<h2>Repository configuration</h2>")
    p.append("<p>Boundgate images include the repository configuration and the fingerprints, installed by "
             "the <code>boundgate-repo</code> package. The sample below is a <strong>reference only</strong>.</p>")
    p.append("<pre id=\"repo-config\"><code>Boundgate: {\n"
             "  url: \"https://pkg.boundgate.org/${ABI}/26.7/latest\",\n"
             "  signature_type: \"fingerprints\",\n"
             "  fingerprints: \"/usr/local/etc/pkg/fingerprints/Boundgate\",\n"
             "  priority: 20,\n"
             "  enabled: yes\n"
             "}</code></pre>")

    p.append("<h2>Files</h2><table><tr><th>File</th><th>Content</th></tr>")
    for f in files:
        event = "repo-setup-copy" if f.endswith(".conf.sample") else "fingerprint-view"
        p.append("<tr><td class='mono'><a href='%s' data-umami-event='%s'>%s</a></td><td>%s</td></tr>"
                 % (e(f), event, e(f), e(file_desc(f))))
    p.append("</table>")

    p.append("""</main>
<footer>Packages carry their own licences. OPNsense&reg; is a registered trademark of Deciso B.V.;
Boundgate is not affiliated with or endorsed by Deciso B.V.
<a href="https://boundgate.org/privacy/">Privacy</a></footer>
<script>
// counts copying of the sample repository configuration (no content is sent)
document.getElementById("repo-config").addEventListener("copy", function () {
  if (window.umami) window.umami.track("repo-setup-copy");
});
</script>
</body>
</html>
""")
    with open(os.path.join(out, "index.html"), "w") as fh:
        fh.write("\n".join(p))

    # search engines: the landing page only, not the repository trees
    with open(os.path.join(out, "robots.txt"), "w") as fh:
        fh.write("User-agent: *\nAllow: /$\nAllow: /index.html\nAllow: /style.css\nAllow: /keys/\nAllow: /sitemap.xml\n"
                 "Disallow: /\n\nSitemap: %ssitemap.xml\n" % SITE)
    with open(os.path.join(out, "sitemap.xml"), "w") as fh:
        fh.write('<?xml version="1.0" encoding="UTF-8"?>\n'
                 '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                 "  <url><loc>%s</loc><lastmod>%s</lastmod></url>\n"
                 "</urlset>\n" % (SITE, time.strftime("%Y-%m-%d", time.gmtime())))


if __name__ == "__main__":
    main()
