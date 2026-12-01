#!/bin/sh
# Runs inside the FreeBSD VM. Builds and signs the catalogue of every
# repository directory under the staging tree, then verifies each one with
# pkg(8) against the fingerprints in this repository, the way a firewall does.
#
# Usage: scripts/pkg-repo.sh <staging-dir>
# Environment: SIGN_HOST, SIGN_PORT (the runner-side signing service).
set -eu

stage=$1
: "${SIGN_HOST:=10.0.2.2}"
: "${SIGN_PORT:?}"
top=$(pwd)
host_abi=$(pkg config abi)

find "$stage" -type d -name All | sort | while read -r all; do
	dir=${all%/All}
	echo "==> ${dir#"$stage"/}"
	pkg repo "$dir" signing_command: nc -N "$SIGN_HOST" "$SIGN_PORT"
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
	pkg -R "$conf" update -f -r Verify
	pkg -R "$conf" rquery -r Verify '    %n-%v'
	rm -rf "$conf" /var/db/pkg/repos/Verify
done
