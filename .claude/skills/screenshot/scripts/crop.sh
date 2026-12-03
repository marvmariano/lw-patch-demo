#!/usr/bin/env bash
# Crop a full-viewport screenshot to a component bbox with 20px padding (macOS only).
# Usage: crop.sh <full.png> <out.png> <X> <Y> <W> <H> <DPR>
#   X Y W H : CSS pixels from element.getBoundingClientRect()
#   DPR     : window.devicePixelRatio at measure time
set -euo pipefail

if [[ "$#" -ne 7 ]]; then
  echo "Usage: $0 <full.png> <out.png> <X> <Y> <W> <H> <DPR>" >&2
  exit 2
fi

FULL="$1"
OUT="$2"
X="$3"
Y="$4"
W="$5"
H="$6"
DPR="$7"
PAD=20

IMG_W=$(sips -g pixelWidth "$FULL" | awk '/pixelWidth/ {print $2}')
IMG_H=$(sips -g pixelHeight "$FULL" | awk '/pixelHeight/ {print $2}')

# CSS px → device px, with padding. Values may be fractional, so use awk.
LEFT=$(awk "BEGIN { v = ($X - $PAD) * $DPR; print (v < 0 ? 0 : int(v)) }")
TOP=$(awk "BEGIN { v = ($Y - $PAD) * $DPR; print (v < 0 ? 0 : int(v)) }")
WIDTH=$(awk "BEGIN { print int(($W + 2 * $PAD) * $DPR) }")
HEIGHT=$(awk "BEGIN { print int(($H + 2 * $PAD) * $DPR) }")

# Clamp so we don't read past the image edge.
if [[ $((LEFT + WIDTH)) -gt "$IMG_W" ]]; then
  WIDTH=$((IMG_W - LEFT))
fi
if [[ $((TOP + HEIGHT)) -gt "$IMG_H" ]]; then
  HEIGHT=$((IMG_H - TOP))
fi

# sips --cropOffset is Y X; -c is H W.
sips --cropOffset "$TOP" "$LEFT" -c "$HEIGHT" "$WIDTH" "$FULL" --out "$OUT" >/dev/null
