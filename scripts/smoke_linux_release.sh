#!/usr/bin/env bash

set -euo pipefail

project_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
release_file="$project_dir/dist/linux/taskMy.bin"
smoke_dir="$(mktemp -d /tmp/taskmy-release-smoke.XXXXXX)"
portable_release="$smoke_dir/taskMy.bin"
data_dir="$smoke_dir/data"

cleanup() {
    rm -rf -- "$smoke_dir"
}

trap cleanup EXIT

if [[ ! -x "$release_file" ]]; then
    echo "Linux release bundle was not found at $release_file." >&2
    exit 1
fi

cp "$release_file" "$portable_release"

set +e
timeout 20s env \
    XDG_DATA_HOME="$data_dir" \
    QT_QPA_PLATFORM=offscreen \
    QT_OPENGL=software \
    QTWEBENGINE_CHROMIUM_FLAGS=--disable-gpu \
    "$portable_release"
application_status=$?
set -e

if [[ "$application_status" -ne 124 ]]; then
    echo "Linux release exited unexpectedly with status $application_status." >&2
    exit 1
fi

database_file="$data_dir/taskMy/taskmy.sqlite3"
if [[ ! -s "$database_file" ]]; then
    echo "Linux release did not create its SQLite database." >&2
    exit 1
fi

echo "Linux release opened and created an isolated SQLite database."
