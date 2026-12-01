# Boundgate package repository

Publishing workflow, signing keys and configuration of the Boundgate pkg(8)
repository, served at <https://pkg.boundgate.org/>.

Boundgate is a firewall operating system based on OPNsense. OPNsense® is a
registered trademark of Deciso B.V.; Boundgate is not affiliated with or
endorsed by Deciso B.V.

This repository contains no source code. The packages are built from their
source repositories and attached to GitHub Releases here; the workflow turns
those release assets into a signed repository on GitHub Pages.

## How firewalls use it

The repository holds only Boundgate's own packages. Everything else (base
system, kernel, third-party packages) keeps coming from the upstream package
repository the firewall is configured with. The `boundgate-repo` package
writes `/usr/local/etc/pkg/repos/Boundgate.conf`
([sample](repos/Boundgate.conf.sample)):

```
Boundgate: {
  url: "https://pkg.boundgate.org/${ABI}/26.7/latest",
  signature_type: "fingerprints",
  fingerprints: "/usr/local/etc/pkg/fingerprints/Boundgate",
  priority: 20,
  enabled: yes
}
```

pkg expands `${ABI}` to the firewall's ABI (for example `FreeBSD:15:amd64`).
Priority 20 is above the upstream repository's 11, so for a package present
in both, the version from this repository is used.

The host name `pkg.boundgate.org` is permanent: every firewall stores it. A
change of hosting is done in DNS only.

## Layout

```
/<ABI>/<series>/<channel>/       pkg repo output: meta, meta.conf,
                                 packagesite.pkg, data.pkg, All/*.pkg
/FreeBSD:15:amd64/26.7/latest/   the 26.7 series (FreeBSD 15, amd64)
/keys/                           public keys, fingerprints, repository config sample
/index.html                      short description
```

Channels: `latest` is the released package set of a series; `test` is used
only to verify the publishing chain and is never configured on production
firewalls.

| Path in this repository | Purpose |
|---|---|
| `channels.json` | which release's assets are published at `<abi>/<series>/<channel>` |
| `fingerprints/Boundgate/{trusted,revoked}/` | fingerprint files, same layout as on the firewall |
| `keys/` | repository signing public keys (PEM) |
| `repos/Boundgate.conf.sample` | client repository configuration |
| `site/` | static pages of the site |
| `scripts/` | staging, catalogue signing and site assembly |
| `.github/workflows/publish.yml` | build, sign and deploy |

## Publishing

1. Attach the `.pkg` files (and optionally a `SHA256SUMS` file) to a GitHub
   Release in this repository.
2. Run the `publish` workflow with the release tag, ABI, series and channel
   (`workflow_dispatch`, or `repository_dispatch` of type `publish` with the
   same fields in `client_payload`). The workflow records the release in
   `channels.json`.
3. The `build` job runs in the `release` environment and waits for a
   reviewer's approval. It downloads the assets of every channel, runs
   `pkg repo` in a FreeBSD 15.1 VM, signs each catalogue, verifies it with
   pkg against `fingerprints/Boundgate/`, and assembles the site.
4. The `deploy` job publishes the site to GitHub Pages.

A Pages deployment replaces the whole site, so the release assets are the
permanent store; the site is rebuilt from them on every run.

### Signing

`pkg repo` is run with `signing_command:`. The signing command in the VM
connects to a signing service on the runner (`scripts/sign-server.py`), which
holds the private key in memory-backed storage (`/dev/shm`) for the duration
of the job, so the key never enters the VM. The private key is stored only
as the secret `PKG_SIGNING_KEY` of the `release` environment and offline by
the maintainers. Packages are not signed individually: the signed catalogue
holds the sha256 of every package.

## Signing keys

RSA 4096. The fingerprint is the sha256 of the public key PEM file.

| Key | Status | Fingerprint (sha256) |
|---|---|---|
| `pkg.boundgate.org.20261201` | trusted, in use | `b7e3b01d7fdc08662653954986fc57c2284eeb420e4ee4f0e104fed56e948c95` |
| `pkg.boundgate.org.2027MMDD` | reserved: next key, not yet generated | - |

Check a downloaded key:

```sh
sha256 -q pkg.boundgate.org.20261201.pub      # FreeBSD
sha256sum pkg.boundgate.org.20261201.pub      # other systems
```

### Rotation

Keys are rotated yearly:

1. Generate the next key offline (`pkg.boundgate.org.<yyyymmdd>`), at the
   latest two months before the current key's first anniversary. Add its
   public key to `keys/` and its fingerprint to
   `fingerprints/Boundgate/trusted/`, and ship the fingerprint in a
   `boundgate-repo` release. The catalogue stays signed with the current key.
2. One release later, replace the `PKG_SIGNING_KEY` secret with the new key.
3. Move the old fingerprint to `fingerprints/Boundgate/revoked/` and ship it
   in `boundgate-repo`.

If a key is compromised, revoke it with a `boundgate-repo` release signed by
the next key, which firewalls already trust. This is why the next key's
fingerprint is always shipped before it is needed.

## Licence

See [LICENSE](LICENSE). Packages carry their own licences.
