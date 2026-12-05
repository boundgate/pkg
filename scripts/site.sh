#!/bin/sh
# Runs on the CI runner. Assembles the Pages site from the signed staging
# tree, the stylesheet and brand assets, the public keys and the fingerprints, and generates
# the landing page.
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
mkdir -p fingerprints/Boundgate/revoked
cp -R fingerprints "$out/keys/"
cp repos/Boundgate.conf.sample "$out/keys/Boundgate.conf.sample"

# the Mature releases (firewalls show a Mature release as <version>M): every release published in the
# mature channel, and the current one
jq '{current: ([.channels[] | select(.channel == "mature") | .release | ltrimstr("v")] | last),
     mature: [(.mature // [])[] | ltrimstr("v")]}' channels.json > "$out/mature.json"

python3 scripts/landing.py "$out"

if find "$out" -type l | grep -q .; then
	echo "symbolic links in the site tree" >&2
	exit 1
fi
find "$out" -type f | sort
