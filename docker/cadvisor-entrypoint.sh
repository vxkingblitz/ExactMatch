#!/bin/sh
set -eu

# Desktop/WSL bind mounts point at the distro, while containers live in the VM.
# Enter the VM mount namespace only on Desktop; retain the Compose network.
if [ -d /proc/1/root/run/desktop ]; then
    container_root=/proc/$$/root
    for loader in /lib/ld-musl-*.so.1; do
        [ -f "$loader" ] || continue
        nsenter -t 1 -m --root=/proc/1/root -- \
            "$container_root$loader" \
            --library-path "$container_root/lib:$container_root/usr/local/lib" \
            "$container_root/usr/bin/cadvisor" --logtostderr "$@" &
        child=$!
        trap 'kill "$child" 2>/dev/null || true; wait "$child" || true; exit 0' TERM INT
        wait "$child"
        exit "$?"
    done
    echo 'cAdvisor loader was not found' >&2
    exit 1
fi
exec /usr/bin/cadvisor --logtostderr "$@"
