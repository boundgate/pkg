#!/usr/bin/env python3
"""Generate the landing page (index.html) of the package repository site, and
robots.txt and sitemap.xml, which list only the landing page.

Usage: landing.py <site-dir>
Reads channels.json, keys/ and fingerprints/ from the working directory.
Only the "mature" and "feature" channels are listed on the page.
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
WEBSITE = "https://boundgate.org/"
GITHUB_ICON = ("M12 2a10 10 0 0 0-3.16 19.49c.5.09.68-.22.68-.48v-1.7c-2.78.6-3.37-1.34-3.37-1.34-.45-1.16-1.11-1.47-1.11-1.47-.91-.62.07-.6.07-.6 1 .07 1.53 1.03 1.53 1.03.9 1.52 2.34 1.08 2.91.83.09-.65.35-1.08.63-1.33-2.22-.25-4.55-1.11-4.55-4.94 0-1.09.39-1.98 1.03-2.68-.1-.25-.45-1.27.1-2.65 0 0 .84-.27 2.75 1.02a9.6 9.6 0 0 1 5 0c1.91-1.29 2.75-1.02 2.75-1.02.55 1.38.2 2.4.1 2.65.64.7 1.03 1.59 1.03 2.68 0 3.84-2.34 4.68-4.57 4.93.36.31.68.92.68 1.85v2.75c0 .27.18.58.69.48A10 10 0 0 0 12 2z")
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
        channels = [c for c in json.load(fh)["channels"] if c["channel"] in ("mature", "feature")]
    channels.sort(key=lambda c: (c["abi"], c["series"], c["channel"] != "mature"))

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
<meta name="color-scheme" content="light dark">
<meta name="theme-color" content="#1F2A33">
<link rel="canonical" href="%s">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="icon" href="/favicon.png" type="image/png" sizes="64x64">
<link rel="icon" href="/favicon.ico" sizes="16x16 32x32 48x48 64x64">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<link rel="stylesheet" href="/assets/brand-tokens.css">
<link rel="stylesheet" href="/assets/site.css">
%s
</head>
<body>
<svg xmlns="http://www.w3.org/2000/svg" style="display:none" aria-hidden="true">
<defs>
<symbol id="i-menu" viewBox="0 0 24 24"><path d="M4 6h16M4 12h16M4 18h16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></symbol>
<symbol id="i-close" viewBox="0 0 24 24"><path d="M6 6l12 12M18 6L6 18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></symbol>
<symbol id="i-github" viewBox="0 0 24 24"><path fill="currentColor" d="%s"/></symbol>
</defs>
</svg>
<a class="skip-link" href="#main">Skip to content</a>

<header class="site-header" id="top">
  <div class="wrap header-inner">
    <a class="brand" href="%s" aria-label="Boundgate home">
      <img src="/assets/img/boundgate-wordmark-light.svg" alt="Boundgate" width="162" height="28">
    </a>
    <button class="nav-toggle" type="button" aria-expanded="false" aria-controls="site-nav">
      <svg class="icon" aria-hidden="true"><use href="#i-menu"/></svg>
      <span class="nav-toggle-label">Menu</span>
    </button>
    <nav class="site-nav" id="site-nav" aria-label="Main">
      <ul>
        <li><a href="%sfeatures/">Features</a></li>
        <li><a href="%sget-started/">Get started</a></li>
        <li><a href="%sdownload/" data-umami-event="download-click">Download</a></li>
      </ul>
      <div class="nav-actions">
        <a class="btn btn-ghost-dark btn-sm" href="%s" data-umami-event="github-click">
          <svg class="icon" aria-hidden="true"><use href="#i-github"/></svg>GitHub</a>
        <a class="btn btn-primary btn-sm" href="%s" data-umami-event="docs-click">Documentation</a>
      </div>
    </nav>
  </div>
</header>

<main id="main">
<section class="page-hero" aria-labelledby="page-title">
  <div class="wrap page-hero-copy">
    <p class="eyebrow">pkg.boundgate.org</p>
    <h1 id="page-title">Boundgate package repository</h1>
    <p class="lead">The signed pkg(8) repository from which Boundgate firewalls install and update
      Boundgate's own packages. Firewalls use it automatically; there is nothing to download here by hand.</p>
  </div>
</section>
""" % (e(DESCRIPTION), SITE, ANALYTICS, GITHUB_ICON, WEBSITE, WEBSITE, WEBSITE, WEBSITE, REPO, DOCS))

    # signing key
    p.append('<section class="section" aria-labelledby="key-title"><div class="wrap">')
    p.append('<header class="section-head"><p class="section-bar">Trust</p>'
             '<h2 id="key-title">Signing key</h2>'
             '<p class="section-lead">Every repository catalogue is signed. Firewalls accept a catalogue only if '
             'the SHA-256 fingerprint of its signing key is in their <code>trusted</code> fingerprint list.</p></header>')
    for _, name, fp in trusted:
        p.append('<article class="card"><h3>%s <span class="chip">Current</span></h3>'
                 '<dl class="facts"><dt>Key ID</dt><dd class="mono">%s</dd>'
                 '<dt>SHA-256 fingerprint</dt><dd class="mono">%s</dd>'
                 '<dt>Created</dt><dd>%s</dd><dt>Type</dt><dd>RSA 4096</dd></dl>'
                 '<div class="links"><a class="btn btn-default btn-sm" href="keys/%s.pub" '
                 'data-umami-event="fingerprint-view">Public key</a>'
                 '<a class="btn btn-default btn-sm" href="keys/fingerprints/Boundgate/trusted/%s" '
                 'data-umami-event="fingerprint-view">Fingerprint file</a></div>'
                 '<p class="note">Key files never change. A new key gets a new dated file; during a rotation the '
                 'previous key\'s fingerprint moves to <code>revoked</code>. Check a downloaded public key with '
                 '<code>sha256 -q pkg.boundgate.org.&lt;date&gt;.pub</code>.</p></article>'
                 % (e(name), e(name), e(fp), e(key_date(name)), e(name), e(name)))
    for _, name, fp in revoked:
        p.append('<article class="card"><h3>%s <span class="chip chip-deny">Revoked</span></h3>'
                 '<dl class="facts"><dt>SHA-256 fingerprint</dt><dd class="mono">%s</dd></dl></article>'
                 % (e(name), e(fp)))
    p.append('</div></section>')

    # repository configuration
    p.append('<section class="section" aria-labelledby="config-title"><div class="wrap">')
    p.append('<header class="section-head"><p class="section-bar">Configuration</p>'
             '<h2 id="config-title">Repository configuration</h2>'
             '<p class="section-lead">Boundgate images include the repository configuration and the fingerprints, '
             'installed by the <code>boundgate-repo</code> package.</p></header>')
    p.append('<article class="card"><h3>Boundgate.conf <span class="chip">Reference only</span></h3>')
    p.append('<p>Path: <code>https://pkg.boundgate.org/${ABI}/&lt;series&gt;/&lt;channel&gt;</code>; '
             'pkg expands <code>${ABI}</code> to the firewall\'s ABI. Channels: <code>mature</code> holds the '
             'Mature release and is the default; <code>feature</code> holds every build and is used by '
             'firewalls set to the Feature channel in System &gt; Firmware &gt; Settings.</p>')
    if channels:
        p.append('<div class="table-wrap"><table class="table"><thead><tr><th>ABI</th><th>Series</th>'
                 '<th>Channel</th><th>Version</th><th>Path</th></tr></thead><tbody>')
        for c in channels:
            path = "%s/%s/%s/" % (c["abi"], c["series"], c["channel"])
            version = c["release"].lstrip("v") + ("M" if c["channel"] == "mature" else "")
            p.append('<tr><td class="mono">%s</td><td>%s</td><td>%s</td><td class="mono">%s</td>'
                     '<td class="mono">/%s</td></tr>'
                     % (e(c["abi"]), e(c["series"]), e(c["channel"].capitalize()), e(version), e(path)))
        p.append('</tbody></table></div>')
    p.append('<pre class="code" id="repo-config"><code>Boundgate: {\n'
             '  url: "https://pkg.boundgate.org/${ABI}/26.7/mature",\n'
             '  signature_type: "fingerprints",\n'
             '  fingerprints: "/usr/local/etc/pkg/fingerprints/Boundgate",\n'
             '  priority: 20,\n'
             '  enabled: yes\n'
             '}</code></pre>')
    p.append('<p class="note">The sample is a reference only: firewalls already have this configuration.</p>'
             '</article></div></section>')

    # files
    p.append('<section class="section" aria-labelledby="files-title"><div class="wrap">')
    p.append('<header class="section-head"><p class="section-bar">Downloads</p>'
             '<h2 id="files-title">Files</h2></header>')
    p.append('<div class="table-wrap"><table class="table"><thead><tr><th>File</th><th>Content</th></tr>'
             '</thead><tbody>')
    for f in files:
        event = "repo-setup-copy" if f.endswith(".conf.sample") else "fingerprint-view"
        p.append('<tr><td class="mono"><a href="%s" data-umami-event="%s">%s</a></td><td>%s</td></tr>'
                 % (e(f), event, e(f), e(file_desc(f))))
    p.append('</tbody></table></div></div></section>')

    p.append("""</main>

<footer class="site-footer">
  <div class="wrap footer-grid">
    <div class="footer-brand">
      <a href="%(w)s" aria-label="Boundgate home"><img src="/assets/img/boundgate-wordmark-light.svg" alt="Boundgate" width="162" height="28"></a>
      <p>The free and open source next-generation firewall.</p>
    </div>
    <nav class="footer-col" aria-label="Product">
      <h2>Product</h2>
      <ul>
        <li><a href="%(w)sfeatures/">Features</a></li>
        <li><a href="%(w)sget-started/">Get started</a></li>
        <li><a href="%(w)shardware/">Hardware requirements</a></li>
        <li><a href="%(w)sdownload/" data-umami-event="download-click">Download</a></li>
      </ul>
    </nav>
    <nav class="footer-col" aria-label="Resources">
      <h2>Resources</h2>
      <ul>
        <li><a href="%(d)s" data-umami-event="docs-click">Documentation</a></li>
        <li><a href="%(d)slatest/release-notes/" data-umami-event="docs-click">Release notes</a></li>
        <li><a href="%(s)s">Package repository</a></li>
        <li><a href="%(w)sannouncements.xml">Announcements (RSS)</a></li>
      </ul>
    </nav>
    <nav class="footer-col" aria-label="Project">
      <h2>Project</h2>
      <ul>
        <li><a href="https://github.com/boundgate" data-umami-event="github-click">GitHub</a></li>
        <li><a href="https://github.com/boundgate/core/security/policy" data-umami-event="github-click">Security policy</a></li>
        <li><a href="https://github.com/boundgate/core/issues" data-umami-event="github-click">Report a problem</a></li>
        <li><a href="%(w)sprivacy/">Privacy</a></li>
      </ul>
    </nav>
  </div>
  <div class="wrap footer-bottom">
    <p>Boundgate is released under the <a href="https://github.com/boundgate/core/blob/HEAD/LICENSE" data-umami-event="github-click">BSD 2-Clause licence</a>. Packages carry their own licences.</p>
    <p>&copy; 2026 Boundgate contributors</p>
  </div>
</footer>
<script>
(function () {
  // mobile navigation
  var toggle = document.querySelector(".nav-toggle"), nav = document.getElementById("site-nav");
  var label = toggle.querySelector(".nav-toggle-label"), use = toggle.querySelector("use");
  function set(open) {
    nav.classList.toggle("is-open", open);
    toggle.setAttribute("aria-expanded", open ? "true" : "false");
    label.textContent = open ? "Close" : "Menu";
    use.setAttribute("href", open ? "#i-close" : "#i-menu");
  }
  toggle.addEventListener("click", function () { set(!nav.classList.contains("is-open")); });
  document.addEventListener("keydown", function (ev) {
    if (ev.key === "Escape" && nav.classList.contains("is-open")) { set(false); toggle.focus(); }
  });
  // counts copying of the sample repository configuration (no content is sent)
  document.getElementById("repo-config").addEventListener("copy", function () {
    if (window.umami) window.umami.track("repo-setup-copy");
  });
})();
</script>
</body>
</html>
""" % {"w": WEBSITE, "d": DOCS, "s": SITE})
    with open(os.path.join(out, "index.html"), "w") as fh:
        fh.write("\n".join(p))

    # search engines: the landing page only, not the repository trees
    with open(os.path.join(out, "robots.txt"), "w") as fh:
        fh.write("User-agent: *\nAllow: /$\nAllow: /index.html\nAllow: /assets/\nAllow: /favicon\nAllow: /apple-touch-icon.png\nAllow: /keys/\nAllow: /sitemap.xml\n"
                 "Disallow: /\n\nSitemap: %ssitemap.xml\n" % SITE)
    with open(os.path.join(out, "sitemap.xml"), "w") as fh:
        fh.write('<?xml version="1.0" encoding="UTF-8"?>\n'
                 '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                 "  <url><loc>%s</loc><lastmod>%s</lastmod></url>\n"
                 "</urlset>\n" % (SITE, time.strftime("%Y-%m-%d", time.gmtime())))


if __name__ == "__main__":
    main()
