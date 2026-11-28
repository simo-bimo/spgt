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
# Optional XML suite name as the first argument (after --build).
suite=spgt-smoke.xml
case "${1:-}" in
    *.xml) suite=$1; shift ;;
esac
case "$suite" in
    spgt-smoke.xml|spgt-correctness.xml) ;;
    *) echo "Unsupported suite: $suite" >&2; exit 2 ;;
esac
# BenchExec's noninteractive cgroup-v2 setup, per upstream instructions.
# Pass extra BenchExec arguments after any --build argument.
exec podman run --rm \
    --cgroups=split \
    --security-opt unmask=/sys/fs/cgroup \
    --security-opt 'unmask=/proc/*' \
    --security-opt seccomp=unconfined \
    --volume "$results:/results:Z" \
    "$image" benchexec "$suite" --outputpath /results/ --read-only-dir / --hidden-dir /home --hidden-dir /tmp "$@"
