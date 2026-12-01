#!/bin/sh
# Runs on the CI runner. Downloads the .pkg assets of every release listed in
# channels.json into <staging-dir>/<abi>/<series>/<channel>/All/ and checks
# them against the release's SHA256SUMS asset when one is attached.
#
# Usage: scripts/stage.sh <staging-dir>
# Environment: GH_TOKEN, GITHUB_REPOSITORY.
set -eu

stage=$1
mkdir -p "$stage"
jq -r '.channels[] | [.abi, .series, .channel, .release] | @tsv' channels.json |
while IFS="$(printf '\t')" read -r abi series channel release; do
	case "$abi/$series/$channel" in
	*..*|/*|*//*) echo "invalid channel path: $abi/$series/$channel" >&2; exit 1 ;;
	esac
	all="$stage/$abi/$series/$channel/All"
	mkdir -p "$all"
	echo "==> $abi/$series/$channel <- release $release"
	# the release download API fails now and then (HTTP 5xx): a few tries
	for try in 1 2 3 4 5; do
		gh release download "$release" -R "$GITHUB_REPOSITORY" -p '*.pkg' -D "$all" --clobber && break
		[ "$try" -lt 5 ] || exit 1
		echo "download failed, retrying in $((try * 10)) s" >&2
		sleep $((try * 10))
	done
	if gh release download "$release" -R "$GITHUB_REPOSITORY" -p SHA256SUMS -D "$all/.." 2>/dev/null; then
		(cd "$all" && sha256sum -c ../SHA256SUMS)
		rm "$all/../SHA256SUMS"
	fi
	ls -l "$all"
done
