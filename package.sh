#!/bin/sh
set -eu
cd "$(dirname "$0")"
test -z "$(git status --porcelain)" || { echo 'Commit reviewed changes first.' >&2; exit 1; }
umask 077
temp=$(mktemp -d)
git archive --format=zip --prefix=tft-copilot/ -o "$temp/transfer.zip" HEAD
mkdir "$temp/tft-copilot"
git bundle create "$temp/tft-copilot/history.bundle" main HEAD
git bundle verify "$temp/tft-copilot/history.bundle"
(cd "$temp" && zip -q transfer.zip tft-copilot/history.bundle)
mv "$temp/transfer.zip" ../tft-copilot.zip
chmod 600 ../tft-copilot.zip
