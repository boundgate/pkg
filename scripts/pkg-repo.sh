#!/bin/sh
# Runs inside the FreeBSD VM. Builds and signs the catalogue of every
# repository directory under the staging tree, then verifies each one with
# pkg(8) against the fingerprints in this repository, the way a firewall does.
#
# Usage: scripts/pkg-repo.sh <staging-dir>
# Environment: SIGN_HOST, SIGN_PORT (the runner-side signing service,
# forwarded into the VM).
set -eu

stage=$1
: "${SIGN_HOST:=127.0.0.1}"
: "${SIGN_PORT:?}"
top=$(pwd)
host_abi=$(pkg config abi)
# pkg parses every file in trusted/ and revoked/; git does not keep the
# empty revoked/ directory.
mkdir -p fingerprints/Boundgate/revoked

nc -z -w 5 "$SIGN_HOST" "$SIGN_PORT" || { echo "signing service not reachable" >&2; exit 1; }

find "$stage" -type d -name All | sort | while read -r all; do
	dir=${all%/All}
	echo "==> ${dir#"$stage"/}"
	pkg repo "$dir" signing_command: nc -N -w 30 "$SIGN_HOST" "$SIGN_PORT"
	# Pages artifacts must not contain symbolic links.
	find "$dir" -type l -delete

	abi=$(echo "${dir#"$stage"/}" | cut -d/ -f1)
	if [ "$abi" != "$host_abi" ]; then
		echo "    verification skipped: ABI $abi differs from the VM ($host_abi)"
		continue
	fi
	conf=$(mktemp -d)
	cat > "$conf/Verify.conf" <<CONF
Verify: {
  url: "file://$top/$dir",
  signature_type: "fingerprints",
  fingerprints: "$top/fingerprints/Boundgate",
  enabled: yes
}
CONF
	# pkg reports a bad or missing signature but may still exit 0, so check
	# its output as well and compare the package count.
	out=$(pkg -R "$conf" update -f -r Verify 2>&1) || { echo "$out"; exit 1; }
	echo "$out"
	if echo "$out" | grep -qiE 'signature|error|failed'; then
		echo "catalogue verification failed" >&2
		exit 1
	fi
	listed=$(pkg -R "$conf" rquery -r Verify '%n-%v' | wc -l | tr -d ' ')
	files=$(find "$all" -name '*.pkg' | wc -l | tr -d ' ')
	pkg -R "$conf" rquery -r Verify '    %n-%v'
	[ "$listed" = "$files" ] || { echo "catalogue lists $listed of $files packages" >&2; exit 1; }
	rm -rf "$conf" /var/db/pkg/repos/Verify
done
