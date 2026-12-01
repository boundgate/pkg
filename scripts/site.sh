#!/bin/sh
# Runs on the CI runner. Assembles the Pages site from the signed staging
# tree, the static pages, the public keys and the fingerprints.
#
# Usage: scripts/site.sh <staging-dir> <site-dir>
set -eu

stage=$1
out=$2
rm -rf "$out"
mkdir -p "$out/keys"
cp -R site/. "$out/"
cp -R "$stage"/. "$out/"
cp keys/*.pub "$out/keys/"
cp -R fingerprints "$out/keys/"
cp repos/Boundgate.conf.sample "$out/keys/Boundgate.conf.sample"

{
	echo '<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">'
	echo '<title>Boundgate package repository: keys</title></head><body>'
	echo '<h1>Repository signing keys</h1><ul>'
	(cd "$out/keys" && find . -type f ! -name index.html | sed 's|^\./||' | sort) |
	while read -r f; do echo "<li><a href=\"$f\">$f</a></li>"; done
	echo '</ul></body></html>'
} > "$out/keys/index.html"

if find "$out" -type l | grep -q .; then
	echo "symbolic links in the site tree" >&2
	exit 1
fi
find "$out" -type f | sort
