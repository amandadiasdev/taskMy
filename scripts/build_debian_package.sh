#!/usr/bin/env bash
set -euo pipefail

project_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
release_file="$project_dir/dist/linux/taskMy.bin"
if [[ ! -x "$release_file" ]]; then
    echo "Build the Linux executable before creating the Debian package." >&2
    exit 1
fi

cd "$project_dir"
version="$("$project_dir/.venv/bin/python" -c 'from backend import __version__; print(__version__)')"
architecture="$(dpkg --print-architecture)"
package_root="$(mktemp -d /tmp/taskmy-package.XXXXXX)"
trap 'rm -rf -- "$package_root"' EXIT
mkdir -p "$package_root/DEBIAN" "$package_root/opt/taskmy" \
    "$package_root/usr/bin" "$package_root/usr/share/applications" \
    "$package_root/usr/share/icons"
install -m 755 "$release_file" "$package_root/opt/taskmy/taskMy.bin"
ln -s /opt/taskmy/taskMy.bin "$package_root/usr/bin/taskmy"
install -m 644 "$project_dir/packaging/linux/taskmy.desktop" "$package_root/usr/share/applications/taskmy.desktop"
cp -R "$project_dir/packaging/linux/icons/hicolor" "$package_root/usr/share/icons/"

cat > "$package_root/DEBIAN/control" <<EOF
Package: taskmy
Version: $version
Section: utils
Priority: optional
Architecture: $architecture
Maintainer: taskMy maintainers
Depends: libc6, libstdc++6, libglib2.0-0, libnss3, libnspr4, libdbus-1-3, libfontconfig1, libfreetype6, libx11-6, libx11-xcb1, libxcb1, libxcb-cursor0, libxcb-icccm4, libxcb-image0, libxcb-keysyms1, libxcb-render-util0, libxcb-xinerama0, libxcb-xkb1, libxkbcommon0, libxkbcommon-x11-0, libasound2 | libasound2t64, libgl1, libegl1
Description: Offline personal tasks, notes and work sessions
 Includes the desktop runtime. No Python or Node.js installation is required.
 User data and backups are preserved during updates and uninstallation.
EOF

dpkg-deb --root-owner-group --build "$package_root" "$project_dir/dist/linux/taskmy_${version}_${architecture}.deb"
