#!/usr/bin/env python3
"""Repository signing service for pkg-repo(8) signing_command.

Runs on the CI runner only. Listens on 127.0.0.1, which the FreeBSD VM
reaches through its user-mode network gateway, so the private key never
enters the VM. Each connection carries the hex digest of one catalogue file
(the input pkg repo writes to the signing command's stdin); the reply is the
SIGNATURE / CERT / END block described in pkg-repo(8).

Usage: sign-server.py <port> <private-key.pem> <public-key.pem>
"""

import re
import socket
import subprocess
import sys

DIGEST = re.compile(rb"^[0-9a-f]{64}$")


def main() -> int:
    port, key, pub = int(sys.argv[1]), sys.argv[2], sys.argv[3]
    with open(pub, "rb") as fh:
        cert = fh.read()
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind(("127.0.0.1", port))
    srv.listen(4)
    print(f"signing service listening on 127.0.0.1:{port}", flush=True)
    while True:
        conn, _ = srv.accept()
        with conn:
            conn.settimeout(30)
            data = b""
            try:
                while len(data) < 256:
                    chunk = conn.recv(256)
                    if not chunk:
                        break
                    data += chunk
                    if b"\n" in data:
                        break
            except socket.timeout:
                pass
            digest = data.strip()
            if not DIGEST.match(digest):
                print("rejected request: not a sha256 hex digest", flush=True)
                continue
            sig = subprocess.run(
                ["openssl", "dgst", "-sign", key, "-sha256", "-binary"],
                input=digest, capture_output=True, check=True,
            ).stdout
            conn.sendall(b"SIGNATURE\n" + sig + b"\nCERT\n" + cert + b"END\n")
            print(f"signed {digest[:12].decode()}...", flush=True)


if __name__ == "__main__":
    sys.exit(main())
