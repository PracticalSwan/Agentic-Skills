#!/bin/bash
# Copyright 2026 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

URL=$1
OUTPUT=$2
if [ -z "$URL" ] || [ -z "$OUTPUT" ]; then
  echo "Usage: $0 <url> <output_path>"
  exit 1
fi
case "$URL" in
  https://*) ;;
  *)
    echo "❌ Error: URL must use https://"
    exit 1
    ;;
esac

IS_STITCH_DOWNLOAD=0
case "$URL" in
  https://stitch.googleapis.com/v1/*:download | \
  https://stitch.googleapis.com/v1/*:download\?* | \
  https://staging-stitch.sandbox.googleapis.com/v1/*:download | \
  https://staging-stitch.sandbox.googleapis.com/v1/*:download\?*)
    IS_STITCH_DOWNLOAD=1
    if [ -z "${STITCH_API_KEY:-}" ]; then
      echo "❌ Error: Stitch DownloadFile URLs require authentication. Use the Stitch MCP download_file tool, or set STITCH_API_KEY."
      exit 1
    fi
    case "$STITCH_API_KEY" in
      *[![:print:]]* | '')
        echo "❌ Error: STITCH_API_KEY contains unsupported characters."
        exit 1
        ;;
    esac
    CURL_API_KEY=${STITCH_API_KEY//\\/\\\\}
    CURL_API_KEY=${CURL_API_KEY//\"/\\\"}
    ;;
esac

OUTPUT_DIR=$(dirname -- "$OUTPUT")
case "$OUTPUT_DIR" in
  /* | ./* | ../*) ;;
  *) OUTPUT_DIR="./$OUTPUT_DIR" ;;
esac
if [ -e "$OUTPUT" ] || [ -L "$OUTPUT" ]; then
  echo "❌ Error: Refusing to overwrite an existing output: $OUTPUT"
  exit 1
fi
if ! mkdir -p -- "$OUTPUT_DIR"; then
  echo "❌ Error: Could not create output directory: $OUTPUT_DIR"
  exit 1
fi
TMP_OUTPUT=$(mktemp "$OUTPUT_DIR/.stitch-download.XXXXXX") || {
  echo "❌ Error: Could not create a temporary file in: $OUTPUT_DIR"
  exit 1
}
cleanup_temp() {
  if [ -n "${TMP_OUTPUT:-}" ] && [ -f "$TMP_OUTPUT" ] && [ ! -L "$TMP_OUTPUT" ]; then
    rm -f -- "$TMP_OUTPUT"
  fi
}
trap cleanup_temp EXIT HUP INT TERM
echo "Initiating high-reliability fetch for Stitch asset..."
if [ "$IS_STITCH_DOWNLOAD" -eq 1 ]; then
  # Pass the key through curl's stdin config so it does not appear in curl's argv.
  # No -L is used with authenticated requests, so redirects cannot receive the key.
  if ! curl -q -f -sS --connect-timeout 10 --compressed --proto '=https' --config - -o "$TMP_OUTPUT" -- "$URL" <<EOF
header = "X-Goog-Api-Key: $CURL_API_KEY"
EOF
  then
    echo "❌ Error: Failed to retrieve content. Check credentials, TLS/SNI, or URL expiration."
    exit 1
  fi
else
  if ! curl -q -L -f -sS --connect-timeout 10 --compressed --proto '=https' --proto-redir '=https' -o "$TMP_OUTPUT" -- "$URL"; then
    echo "❌ Error: Failed to retrieve content. Check TLS/SNI or URL expiration."
    exit 1
  fi
fi

if [ "$IS_STITCH_DOWNLOAD" -eq 1 ]; then
  if command -v node >/dev/null 2>&1; then
    if ! node -e '
const fs = require("fs");
const p = process.argv[1];
const parsed = JSON.parse(fs.readFileSync(p, "utf8"));
if (typeof parsed.dataString !== "string") {
  throw new Error("Missing dataString in Stitch DownloadFile response");
}
if (parsed.imageMetadata) {
  fs.writeFileSync(p, Buffer.from(parsed.dataString, "base64"));
} else {
  fs.writeFileSync(p, parsed.dataString, "utf8");
}
' "$TMP_OUTPUT"; then
      echo "❌ Error: Failed to unwrap Stitch DownloadFile JSON payload."
      exit 1
    fi
  elif command -v python3 >/dev/null 2>&1; then
    if ! python3 -c '
import base64, json, sys
p = sys.argv[1]
with open(p, "r", encoding="utf-8") as f:
    parsed = json.load(f)
ds = parsed.get("dataString")
if not isinstance(ds, str):
    raise ValueError("Missing dataString in Stitch DownloadFile response")
if parsed.get("imageMetadata"):
    with open(p, "wb") as f:
        f.write(base64.b64decode(ds))
else:
    with open(p, "w", encoding="utf-8") as f:
        f.write(ds)
' "$TMP_OUTPUT"; then
      echo "❌ Error: Failed to unwrap Stitch DownloadFile JSON payload."
      exit 1
    fi
  else
    echo "❌ Error: node or python3 is required to unwrap Stitch DownloadFile JSON."
    exit 1
  fi
fi

if [ -e "$OUTPUT" ] || [ -L "$OUTPUT" ]; then
  echo "❌ Error: Output appeared during download; preserving both files: $OUTPUT"
  exit 1
fi
if ! ln -- "$TMP_OUTPUT" "$OUTPUT"; then
  echo "❌ Error: Could not safely create output without overwriting: $OUTPUT"
  exit 1
fi
if ! rm -f -- "$TMP_OUTPUT"; then
  echo "❌ Error: Output is ready, but the temporary link could not be removed: $TMP_OUTPUT"
  exit 1
fi
TMP_OUTPUT=""
trap - EXIT HUP INT TERM
echo "✅ Successfully retrieved asset at: $OUTPUT"
exit 0
