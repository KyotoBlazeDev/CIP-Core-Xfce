#!/bin/sh
# SPDX-License-Identifier: MIT
set -eu

repo=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
fix=$repo/recipes-core/images/files/cip-xfce-fix-tmpfiles
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
vendor=$tmp/usr/lib/tmpfiles.d
overrides=$tmp/etc/tmpfiles.d
mkdir -p "$vendor" "$tmp/home/root"
ln -s home/root "$tmp/root"

# Older Debian releases may ship neither conflict.
printf '%s\n' 'L /var/lock - - - - ../run/lock' > "$vendor/legacy.conf"
sh "$fix" "$tmp"
test ! -e "$overrides/legacy.conf"
test ! -e "$overrides/provision.conf"

cat > "$vendor/provision.conf" <<'RULES'
f^ /etc/hosts - - - - network.hosts
d- /root :0700 root :root -
d- /root/.ssh :0700 root :root -
f^ /root/.ssh/authorized_keys :0600 root :root - ssh.authorized_keys.root
RULES
cat > "$vendor/legacy.conf" <<'RULES'
d /run/lock 0755 root root -
L /var/lock - - - - ../run/lock
d /run/lock/subsys 0755 root root -
L$ /var/log/README - - - - ../../usr/share/doc/systemd/README.logs
r! /fastboot
RULES
# Keep the only rule on systems without Debian's 1777 definition.
sh "$fix" "$tmp"
test ! -e "$overrides/legacy.conf"

printf '%s\n' 'd /run/lock 1777 root root - -' > "$vendor/debian.conf"
sh "$fix" "$tmp"
test "$(readlink "$tmp/root")" = home/root
tail -n +2 "$vendor/legacy.conf" | diff - "$overrides/legacy.conf"
printf '%s\n' 'f^ /etc/hosts - - - - network.hosts' \
    'd- /home/root 0700 root root -' \
    'd- /home/root/.ssh :0700 root :root -' \
    'f^ /home/root/.ssh/authorized_keys :0600 root :root - ssh.authorized_keys.root' |
    diff - "$overrides/provision.conf"

# Preserve the override installed by change-root-homedir on Trixie.
provision=$repo/recipes-core/change-root-homedir/files/provision.conf
cp "$provision" "$overrides/provision.conf"
sh "$fix" "$tmp"
cmp "$provision" "$overrides/provision.conf"
grep -qx 'd- /home/root 0700 root root -' "$provision"

# Exercise actual tmpfiles behavior when the test is run as root.
if [ "$(id -u)" -eq 0 ] && command -v systemd-tmpfiles >/dev/null; then
    systemd-tmpfiles --create --root="$tmp" \
        --prefix=/home/root --prefix=/run/lock --prefix=/var/lock \
        debian.conf legacy.conf provision.conf
    test "$(stat -c '%a %u %g' "$tmp/home/root")" = '700 0 0'
    test "$(stat -c '%a %u %g' "$tmp/run/lock")" = '1777 0 0'
    test -d "$tmp/run/lock/subsys"
    test "$(readlink "$tmp/var/lock")" = ../run/lock
    test "$(readlink "$tmp/root")" = home/root
fi
