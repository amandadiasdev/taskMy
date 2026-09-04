#!/usr/bin/env bash

set -euo pipefail

project_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
virtual_environment="$project_dir/.venv"
release_directory="$project_dir/dist/linux"
release_file="$release_directory/taskMy.bin"

if [[ ! -x "$virtual_environment/bin/pyside6-deploy" ]]; then
    echo "PySide6 deployment tools were not found in $virtual_environment." >&2
    echo "Create the project environment and install the application first." >&2
    exit 1
fi

cd "$project_dir"
source "$virtual_environment/bin/activate"

npm --prefix frontend run build
mkdir -p "$release_directory"
rm -f "$release_file"

runtime_config="$(mktemp "$project_dir/.pysidedeploy.XXXXXX.spec")"
trap 'rm -f -- "$runtime_config"' EXIT
cp "$project_dir/pysidedeploy.spec" "$runtime_config"

pyside6-deploy \
    -c "$runtime_config" \
    --force \
    --nuitka-version=4.1.1

if [[ ! -x "$release_file" ]]; then
    echo "Linux release bundle was not created at $release_file." >&2
    exit 1
fi

echo "Linux release bundle created at $release_file"
