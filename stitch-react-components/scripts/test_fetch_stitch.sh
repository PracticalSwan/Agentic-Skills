#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)
FETCH_SCRIPT="$SCRIPT_DIR/fetch-stitch.sh"
TEST_PARENT=${TMPDIR:-/tmp}
TEST_PARENT=$(cd -- "$TEST_PARENT" && pwd -P)
TEST_ROOT=$(mktemp -d "$TEST_PARENT/stitch-fetch-test.XXXXXX") || {
  echo "Could not create a test directory under $TEST_PARENT" >&2
  exit 1
}

cleanup() {
  case "$(basename -- "$TEST_ROOT")" in
    stitch-fetch-test.*) ;;
    *) echo "Refusing unsafe test cleanup: $TEST_ROOT" >&2; return 1 ;;
  esac
  if [ ! -d "$TEST_ROOT" ] || [ -L "$TEST_ROOT" ] || \
      [ "$(dirname -- "$TEST_ROOT")" != "$TEST_PARENT" ]; then
    echo "Refusing unsafe test cleanup: $TEST_ROOT" >&2
    return 1
  fi
  rm -rf -- "$TEST_ROOT"
  [ ! -e "$TEST_ROOT" ] || { echo "Test cleanup failed: $TEST_ROOT" >&2; return 1; }
}
trap cleanup EXIT

fail() {
  echo "FAIL: $*" >&2
  exit 1
}

FAKE_BIN="$TEST_ROOT/fake-bin"
mkdir -- "$FAKE_BIN"
cat > "$FAKE_BIN/curl" <<'MOCK_CURL'
#!/usr/bin/env bash
set -euo pipefail
printf '%s\n' "$@" > "$CURL_ARGS_FILE"
output=''
config=''
while [ "$#" -gt 0 ]; do
  case "$1" in
    -o) output=$2; shift 2 ;;
    --config)
      if [ "$2" = '-' ]; then config=$(cat); fi
      shift 2
      ;;
    *) shift ;;
  esac
done
printf '%s' "$config" > "$CURL_CONFIG_FILE"
[ -n "$output" ] || { echo 'mock curl did not receive -o' >&2; exit 90; }
if [ -n "${RACE_OUTPUT:-}" ]; then printf 'concurrent output' > "$RACE_OUTPUT"; fi
if [ "${MOCK_CURL_FAIL:-0}" = 1 ]; then exit 22; fi
printf '%s' "$MOCK_CURL_BODY" > "$output"
MOCK_CURL
chmod 700 "$FAKE_BIN/curl"

TEST_DIR="$TEST_ROOT/output with spaces"
mkdir -- "$TEST_DIR"
OUTPUT="$TEST_DIR/download.html"
CURL_ARGS_FILE="$TEST_ROOT/curl-args"
CURL_CONFIG_FILE="$TEST_ROOT/curl-config"
DOWNLOAD_URL='https://stitch.googleapis.com/v1/projects/p1/screens/s1:download'

if (
  unset STITCH_API_KEY
  PATH="$FAKE_BIN:$PATH" CURL_ARGS_FILE="$CURL_ARGS_FILE" \
    CURL_CONFIG_FILE="$CURL_CONFIG_FILE" MOCK_CURL_BODY='{}' \
    bash "$FETCH_SCRIPT" "$DOWNLOAD_URL" "$OUTPUT"
); then
  fail 'authenticated download succeeded without an API key'
fi
[ ! -e "$CURL_ARGS_FILE" ] && [ ! -e "$OUTPUT" ] || fail 'missing key reached curl or created output'

if (
  PATH="$FAKE_BIN:$PATH" CURL_ARGS_FILE="$CURL_ARGS_FILE" \
    CURL_CONFIG_FILE="$CURL_CONFIG_FILE" MOCK_CURL_BODY='{}' \
    STITCH_API_KEY=$'bad\nkey' bash "$FETCH_SCRIPT" "$DOWNLOAD_URL" "$OUTPUT"
); then
  fail 'API key containing a control character was accepted'
fi
[ ! -e "$CURL_ARGS_FILE" ] || fail 'invalid key reached curl'

PATH="$FAKE_BIN:$PATH" CURL_ARGS_FILE="$CURL_ARGS_FILE" \
  CURL_CONFIG_FILE="$CURL_CONFIG_FILE" MOCK_CURL_BODY='{"dataString":"<p>unwrapped</p>"}' \
  STITCH_API_KEY='test_key-123' bash "$FETCH_SCRIPT" "$DOWNLOAD_URL" "$OUTPUT"
[ "$(cat -- "$OUTPUT")" = '<p>unwrapped</p>' ] || fail 'authenticated payload did not unwrap'
AUTH_ARGS=$(cat -- "$CURL_ARGS_FILE")
[ "$(printf '%s\n' "$AUTH_ARGS" | sed -n '1p')" = '-q' ] || fail 'curl loaded ambient configuration'
case "$AUTH_ARGS" in *-L*) fail 'authenticated request followed redirects' ;; esac
case "$AUTH_ARGS" in *test_key-123*) fail 'API key appeared in curl argv' ;; esac
case "$(cat -- "$CURL_CONFIG_FILE")" in
  *'X-Goog-Api-Key: test_key-123'*) ;;
  *) fail 'API key was not passed through curl stdin config' ;;
esac

ESCAPED_OUTPUT="$TEST_DIR/escaped.html"
PATH="$FAKE_BIN:$PATH" CURL_ARGS_FILE="$CURL_ARGS_FILE" \
  CURL_CONFIG_FILE="$CURL_CONFIG_FILE" MOCK_CURL_BODY='{"dataString":"escaped"}' \
  STITCH_API_KEY='test"quoted' bash "$FETCH_SCRIPT" "$DOWNLOAD_URL" "$ESCAPED_OUTPUT"
[ "$(cat -- "$ESCAPED_OUTPUT")" = 'escaped' ] || fail 'escaped API-key request failed'
case "$(cat -- "$CURL_CONFIG_FILE")" in
  *'X-Goog-Api-Key: test\"quoted'*) ;;
  *) fail 'API key quote was not escaped in curl config' ;;
esac

if find "$TEST_ROOT" -name '.stitch-download.*' -print -quit | grep -q .; then
  fail 'temporary download file remained after success'
fi

if (
  PATH="$FAKE_BIN:$PATH" CURL_ARGS_FILE="$CURL_ARGS_FILE" \
    CURL_CONFIG_FILE="$CURL_CONFIG_FILE" MOCK_CURL_BODY='partial' MOCK_CURL_FAIL=1 \
    bash "$FETCH_SCRIPT" 'https://example.com/failing-file' "$TEST_DIR/failed.html"
); then
  fail 'failed curl transfer was accepted'
fi
[ ! -e "$TEST_DIR/failed.html" ] || fail 'failed curl transfer created final output'
if find "$TEST_ROOT" -name '.stitch-download.*' -print -quit | grep -q .; then
  fail 'temporary download file remained after transfer failure'
fi

EXISTING="$TEST_DIR/existing.html"
printf 'preserve this' > "$EXISTING"
rm -f -- "$CURL_ARGS_FILE"
if (
  PATH="$FAKE_BIN:$PATH" CURL_ARGS_FILE="$CURL_ARGS_FILE" \
    CURL_CONFIG_FILE="$CURL_CONFIG_FILE" MOCK_CURL_BODY='overwrite' \
    bash "$FETCH_SCRIPT" 'https://example.com/file' "$EXISTING"
); then
  fail 'existing output was overwritten'
fi
[ "$(cat -- "$EXISTING")" = 'preserve this' ] || fail 'existing output changed'
[ ! -e "$CURL_ARGS_FILE" ] || fail 'existing output reached curl'

RACE_OUTPUT="$TEST_DIR/raced.html"
if (
  PATH="$FAKE_BIN:$PATH" CURL_ARGS_FILE="$CURL_ARGS_FILE" \
    CURL_CONFIG_FILE="$CURL_CONFIG_FILE" MOCK_CURL_BODY='download' \
    RACE_OUTPUT="$RACE_OUTPUT" bash "$FETCH_SCRIPT" 'https://example.com/file' "$RACE_OUTPUT"
); then
  fail 'concurrent output was overwritten'
fi
[ "$(cat -- "$RACE_OUTPUT")" = 'concurrent output' ] || fail 'concurrent output changed'

rm -f -- "$CURL_ARGS_FILE"
if (PATH="$FAKE_BIN:$PATH" CURL_ARGS_FILE="$CURL_ARGS_FILE" \
    CURL_CONFIG_FILE="$CURL_CONFIG_FILE" MOCK_CURL_BODY='x' \
    bash "$FETCH_SCRIPT" 'http://example.com/file' "$TEST_DIR/http.html"); then
  fail 'non-HTTPS URL was accepted'
fi
[ ! -e "$CURL_ARGS_FILE" ] || fail 'non-HTTPS URL reached curl'

rm -f -- "$CURL_ARGS_FILE"
if (PATH="$FAKE_BIN:$PATH" CURL_ARGS_FILE="$CURL_ARGS_FILE" \
    CURL_CONFIG_FILE="$CURL_CONFIG_FILE" MOCK_CURL_BODY='{}' \
    STITCH_API_KEY='test_key-123' bash "$FETCH_SCRIPT" "$DOWNLOAD_URL" "$TEST_DIR/bad-json.html" 2>/dev/null); then
  fail 'malformed DownloadFile response was accepted'
fi
[ ! -e "$TEST_DIR/bad-json.html" ] || fail 'malformed response created final output'
if find "$TEST_ROOT" -name '.stitch-download.*' -print -quit | grep -q .; then
  fail 'temporary download file remained after failure'
fi

PATH="$FAKE_BIN:$PATH" CURL_ARGS_FILE="$CURL_ARGS_FILE" \
  CURL_CONFIG_FILE="$CURL_CONFIG_FILE" MOCK_CURL_BODY='plain html' \
  bash "$FETCH_SCRIPT" 'https://example.com/file' "$TEST_DIR/plain.html"
[ "$(cat -- "$TEST_DIR/plain.html")" = 'plain html' ] || fail 'HTTPS download failed'
case "$(cat -- "$CURL_ARGS_FILE")" in *-L*) ;; *) fail 'public HTTPS fetch omitted redirects' ;; esac
[ "$(sed -n '1p' "$CURL_ARGS_FILE")" = '-q' ] || fail 'public curl loaded ambient configuration'

echo "PASS: fetch-stitch security and output checks ($FETCH_SCRIPT)"
