# SPGT BenchExec + rootless Podman (Phase 4.1)

This is the SPGT-only baseline. Other planners and expanded task sets will be
added in Phase 4.4. Requires Linux, rootless Podman, and functional delegated
cgroups v2 for BenchExec. Do **not** use `--no-container` for official runs.

From the repository root:

```sh
benchmarks/benchexec/podman/run.sh --build
```

Later runs can omit `--build`. Results are written to
`benchmarks/benchexec/podman-results/` and are not copied into the image.
Pass BenchExec options (e.g. `-r sas-basic`) to `run.sh`.
Override `SPGT_BENCH_IMAGE` or `SPGT_BENCH_RESULTS` if desired.

The image installs dependencies exported from `uv.lock`, with a **documented
Clingo override to 5.8.0** for Python 3.13 compatibility. Do not compare these
results to runs on other Clingo builds without recording the difference.

The `spgt-smoke.xml` suite runs SAS `p01` and `p03` with CPU/memory limits
provided by BenchExec. Crucially, the tool adapter does **not** pass SPGT's
`--time_limit` (which activates the different Clingo subprocess execution path).
Use the BenchExec XML to configure limits, and its results XML for CPU time,
wall time, memory and status. `planner_time` is SPGT's own wall-clock metric.

The Podman runner uses `--read-only-dir /`, `--hidden-dir /home`, and
`--hidden-dir /tmp` for BenchExec isolation. The tool adapter passes
`--temp_dir /tmp/spgt-benchexec` to SPGT (unless explicitly overridden), so
SAS translation and generated ASP files are writable per task. `--hidden-dir
/tmp` also ensures concurrent tasks do not share these files. A failed SPGT
process is classified as `ERROR` instead of `unknown`.

For a native Linux run using an existing virtual environment:

```sh
cd benchmarks/benchexec
../../.venv/bin/benchexec spgt-smoke.xml --outputpath ./results/
```

Podman/cgroup setup follows the [upstream BenchExec container guide](https://github.com/sosy-lab/benchexec/blob/main/doc/benchexec-in-container.md).
If Podman reports cgroup or permission errors, verify rootless cgroup delegation
on the host; do not silently fall back to unbounded benchmark execution.

## Correctness suite (Commit 4.13)

The default `spgt-smoke.xml` still checks only SAS acrobatics `p01` and `p03`.
To run the larger correctness suite:

```sh
benchmarks/benchexec/podman/run.sh --build spgt-correctness.xml
# After rebuilding, omit --build:
benchmarks/benchexec/podman/run.sh spgt-correctness.xml
```

The correctness suite includes SAS reachability (`p01`, `p02`, `p03`), manual
translation (`p03`), and four symbolic PPLTL goals on `p01` (Since, negated
Since, nested Since, Yesterday). The `p03` runs start directly at 16 nodes to
avoid measuring lower-bound exploration in a correctness smoke test. This
**does not** establish minimal controller size, or independently validate PPLTL
histories; these are reference outputs from earlier checked runs.

BenchExec status `true` means SPGT reported a solution. For an automated check
of **status and expected node count**, run the checker on the eight XML results
from **one** correctness suite invocation (adjust the glob to match that run):

```sh
python benchmarks/benchexec/verify_correctness.py \
    benchmarks/benchexec/podman-results/spgt-correctness.<timestamp>.results.*.xml.bz2
```

Inspect the result filenames first: do not combine several benchmark runs in
one check. The checker fails on missing, duplicate, unexpected or mismatched
results. Inspect the BenchExec log archive for any execution errors. It checks
solver-reported status and size, **not** policy semantics; the independent
controller validator and Phase 4.3 history-aware validator are separate checks.

Unsolvable instances are intentionally excluded from this success-only suite:
SPGT's controller-size search can continue indefinitely on unsatisfiable
instances, so a timeout is not evidence of unsatisfiability. We will add
negative instances once the runner can report meaningful bounded outcomes.
