#!/bin/sh
# Build and run BenchExec in a rootless Podman container.
set -eu
repo_root=$(CDPATH= cd -- "$(dirname -- "$0")/../../.." && pwd)
image=${SPGT_BENCH_IMAGE:-localhost/spgt-bench:4.1}
results=${SPGT_BENCH_RESULTS:-"$repo_root/benchmarks/benchexec/podman-results"}
mkdir -p "$results"
if [ "${1:-}" = "--build" ]; then
    podman build -f "$repo_root/benchmarks/benchexec/podman/Containerfile" -t "$image" "$repo_root"
    shift
fi
# BenchExec's noninteractive cgroup-v2 setup, per upstream instructions.
# Pass extra BenchExec arguments after any --build argument.
exec podman run --rm \
    --cgroups=split \
    --security-opt unmask=/sys/fs/cgroup \
    --security-opt 'unmask=/proc/*' \
    --security-opt seccomp=unconfined \
    --volume "$results:/results:Z" \
    "$image" benchexec spgt-smoke.xml --outputpath /results/ --read-only-dir / --hidden-dir /home --hidden-dir /tmp "$@"
