#!/usr/bin/env bash
# Secret scan of the staged diff, run by every routine between `git add` and
# `git commit` (#280). The CI secret scan (.github/workflows/secret-scan.yml)
# runs after a push, when a committed credential is already public; this one
# runs before anything leaves the machine.
#
# Scanner: gitleaks at the version CI pins, downloaded from the GitHub release
# and checksum-verified (sha256 from gitleaks_<version>_checksums.txt), cached
# under $GITLEAKS_CACHE (default ~/.cache/trading-routine). GITLEAKS_BIN names
# another binary instead (tests). There is no fallback to an unpinned scanner
# or to no scan.
#
# Usage: bash scripts/scan_staged.sh   (from the repository root)
# Exit codes: 0 staged diff clean · 1 a secret was found (redacted in the
# output): do not commit or push · 3 scanner unavailable (unsupported platform,
# download or checksum failure, scanner error): do not push.
set -euo pipefail

GITLEAKS_VERSION="8.30.1"
LEAK_EXIT=7 # gitleaks' exit code for a finding, distinct from its own errors

unavailable() {
  echo "SECRET SCAN UNAVAILABLE: $1 (scripts/scan_staged.sh exit 3: do not push)" >&2
  exit 3
}

scanner() {
  if [ -n "${GITLEAKS_BIN:-}" ]; then
    [ -x "$GITLEAKS_BIN" ] || unavailable "GITLEAKS_BIN=$GITLEAKS_BIN is not executable"
    echo "$GITLEAKS_BIN"
    return
  fi
  local os arch platform sha
  os=$(uname -s)
  arch=$(uname -m)
  case "$os/$arch" in
    Linux/x86_64) platform=linux_x64 ;;
    Linux/aarch64 | Linux/arm64) platform=linux_arm64 ;;
    Darwin/arm64) platform=darwin_arm64 ;;
    Darwin/x86_64) platform=darwin_x64 ;;
    *) unavailable "no pinned gitleaks for platform $os/$arch" ;;
  esac
  case "$platform" in
    linux_x64) sha=551f6fc83ea457d62a0d98237cbad105af8d557003051f41f3e7ca7b3f2470eb ;;
    linux_arm64) sha=e4a487ee7ccd7d3a7f7ec08657610aa3606637dab924210b3aee62570fb4b080 ;;
    darwin_arm64) sha=b40ab0ae55c505963e365f271a8d3846efbc170aa17f2607f13df610a9aeb6a5 ;;
    darwin_x64) sha=dfe101a4db2255fc85120ac7f3d25e4342c3c20cf749f2c20a18081af1952709 ;;
  esac
  local dir="${GITLEAKS_CACHE:-$HOME/.cache/trading-routine}/gitleaks-$GITLEAKS_VERSION-$platform"
  if [ -x "$dir/gitleaks" ]; then
    echo "$dir/gitleaks"
    return
  fi
  local tarball="gitleaks_${GITLEAKS_VERSION}_${platform}.tar.gz"
  local tmp
  tmp=$(mktemp -d)
  curl -sSfL -o "$tmp/$tarball" \
    "https://github.com/gitleaks/gitleaks/releases/download/v${GITLEAKS_VERSION}/$tarball" \
    || { rm -rf "$tmp"; unavailable "download of $tarball failed"; }
  local got
  if command -v sha256sum >/dev/null; then
    got=$(sha256sum "$tmp/$tarball" | cut -d' ' -f1)
  else
    got=$(shasum -a 256 "$tmp/$tarball" | cut -d' ' -f1)
  fi
  [ "$got" = "$sha" ] || { rm -rf "$tmp"; unavailable "checksum mismatch for $tarball"; }
  tar -xzf "$tmp/$tarball" -C "$tmp" gitleaks || { rm -rf "$tmp"; unavailable "cannot unpack $tarball"; }
  mkdir -p "$dir"
  mv "$tmp/gitleaks" "$dir/gitleaks"
  rm -rf "$tmp"
  echo "$dir/gitleaks"
}

bin=$(scanner)
set +e
"$bin" git --staged --redact --no-banner --exit-code "$LEAK_EXIT" .
rc=$?
set -e
case "$rc" in
  0)
    echo "SECRET SCAN CLEAN: staged diff"
    exit 0
    ;;
  "$LEAK_EXIT")
    echo "SECRET FOUND in the staged diff (redacted above): do not commit or push; git reset, remove it, re-stage" >&2
    exit 1
    ;;
  *) unavailable "gitleaks exited $rc" ;;
esac
