# SPGT: Small Plans for Good Times

A planner for Fully Observable Non-Deterministic (FOND) Planning domains with temporal goals specified in Pure-Past Linear Temporal Logic (PPLTL). This was produced as part of my Honours Thesis in Computer Science at the University of Sydney in 2025.

This planner is an extension of the [cfond-asp](https://github.com/ssardina-research/cfond-asp) planner, which adds support for goals specified in finite domain propositional logic and PPLTL. It is written largely in Answer Set Programming (ASP), and uses the [clingo](https://potassco.org/clingo/) ASP solver from the [Potassco collection](https://potassco.org/).

## Installation

There are two ways to install the planner. One can either use `pip` to install it directly from this repository:
```bash
pip install git+https://github.com/simo-bimo/spgt.git
# or
python3 -m pip install git+https://github.com/simo-bimo/spgt.git
```
Alternatively, one can first clone the repository and then install it with `pip`. This has the advantage of giving access to some of the benchmarks, and allows package to be installed as editable for development:
```bash
git clone https://github.com/simo-bimo/spgt.git
cd spgt
pip install .
# or to install as an editable package for development
pip install -e .
```
In either case, the `spgt` command is available then available in the terminal.

## Usage

The planner requires a planning domain and problem instance file, both specified in [PDDL](https://github.com/fareskalaboud/LearnPDDL). The general format is:
```bash
spgt <domain-file> <instance-file> [flags]
```
To use one of the example problems present in the repository one may run
```bash
cd spgt/benchmarks/domains/
spgt acrobatics/domain.pddl acrobatics/p01.pddl
```
The planner will then attempt to solve the given instance iteratively, by increasing the number of nodes in the controller until a solution is found. When done, there will be an `output` folder which contains two files. `instance.lp` is the translated FOND Problem in ASP. `output.lp` is the output of clingo solver, which encodes a controller in the `node/1`, `policy/2` and `next/3` ASP atoms.

To see a visual representation of the controller the planner calculates, one can add the `-gr` or `--graph` flags. This invokes [clingraph](https://potassco.org/clingraph/) to generate a graph of the resulting controller, stored in `output/graph_default.png`. The nodes are labelled with the actions they take. The initial node is bold and the final node double-lined.

### Symbolic PPLTL goals

By default SPGT uses the `sas` backend (Fast Downward via `translator-fond`).
Custom goals can refer to **grounded PDDL propositions** rather than numeric SAS
variable/value IDs. For example, from the repository root:

```bash
uv run spgt benchmarks/domains/acrobatics/domain.pddl \
  benchmarks/domains/acrobatics/p01.pddl \
  --goal='TS(up()) & position(p1)' --reg-depth '2k+5'
```

The single quotes are important in interactive Bash: `!` triggers history
expansion inside double quotes. For example, a negated symbolic goal is:

```bash
uv run spgt benchmarks/domains/acrobatics/domain.pddl \
  benchmarks/domains/acrobatics/p01.pddl \
  --goal='TS(!up()) & position(p1)' --goal-format symbolic
```

The symbolic syntax is:

| Expression | Meaning |
| --- | --- |
| `up()`, `position(p1)` | Grounded PDDL propositions |
| `!A` | Negation |
| `A & B`, `A | B` | Conjunction, disjunction |
| `Y(A)` | Yesterday (strong past) |
| `A S B` | Since |
| `A Z B` | Dual Since |
| `TS(A)` | Once in the past, shorthand for `T S A` |
| `T`, `F` | True, false |

Parentheses group formulas. Precedence (highest to lowest) is unary
`!`/`Y`, `S`/`Z`, `&`, `|`. Use parentheses when in doubt.
The compiler accepts PDDL **atom names**: write `!up()` instead of
`up()=falseValue`, and `position(p1)` instead of `position=p1`.

A nested example, verified on acrobatics `p01`, is
`--goal='TS(TS(up())) & position(p1)'`.

Use `--goal=?` to list available grounded propositions. In symbolic mode the
translator preserves variables that Fast Downward would otherwise prune as
irrelevant to the *original* PDDL goal. This may increase translation, grounding,
and solving costs. **Static, unreachable, or otherwise eliminated propositions
may still be unavailable.** In that case SPGT reports a missing proposition
rather than silently interpreting it incorrectly.

### Other useful options

- `--translator sas|manual`: select the SAS backend (default) or the deprecated manual translator, retained for ablation studies.
- `--goal-format auto|symbolic|numeric`: auto-detect numeric SAS assignments (default); `symbolic` requires SAS translation. Numeric goals such as `TS(0=0) & 1=1` are intended for debugging and are not stable across translations.
- `--keep-sas`: retain the generated SAS file as `<temp_dir>/output.sas`.
- `-td <directory>` / `--temp_dir <directory>`: directory for output files.
- `--start_size <n>`: start controller search at `n` nodes.
- `--reg-depth '2k+5'`: set the regression depth as an expression in controller nodes `k` (default: 32).
- `--no-reg-cache`, `--debug-regression`: disable regression memoisation or print regression statistics.
- `--strong`: synthesize a strong rather than strong-cyclic controller.
- `-gr` / `--graph`: render the controller graph with Clingraph.
- `--subprocess`, `--clingo_path`, `--clingo_args`: configure the subprocess solver path. Python-regression features such as `--reg-depth` require the in-process Clingo API.
- `--time_limit`: apply a subprocess solver time limit (not compatible with Python-regression depth expressions).

For automated testing, run `uv run python -m unittest discover -s test -v`.
To include slower integration tests (which use timeouts), set
`SPGT_RUN_SLOW_TESTS=1`.

## Historical examples using the deprecated manual syntax

The following thesis-era examples use the **manual translator** and its legacy
assignment syntax. They are retained for reference; the recommended SAS CLI
syntax for new goals is described above.


As an example, we may run:
```
# pwd = spgt/benchmarks/domains/
spgt acrobatics/domain.pddl\
 acrobatics/p03.pddl\
 --translator manual\
 --graph \
 --goal="(Y(Y(Y(Y(Y(position=p0)))))&((position=p0)S(position=p1)))&(up() = trueValue)"
```
This should produce an instance similar to [this one](examples/acrobatics_p03_ppltl/instance.lp) and an output similar to [this one](examples/acrobatics_p03_ppltl/output.lp). They may not be identical, as there are multiple solutions to this planning problem. One possible graph output is as below:

![Graph of a strong-cyclic controller for a PPLTL objective in the acrobatics domain.](examples/acrobatics_p03_ppltl/graph_default.png)

Notice the controller walks from position `0` to `1`, then `2` and back to `1` then `0`, before climbing onto the beam. This means that five states ago (the initial node), the agent was in position `0`, and it has been in position `0` since it was last in position `1`, at the fourth node (confusingly labelled `Node 1` in our graph). Climbing up also makes `top()` true, and so we find the goal is satisfied.

---
We can make the goal more complicated by swapping positions `1` and `0` for some other positions. This requires the planner to climb first, `p0` is the only location with the ladder to get on the beam. Running:

```bash
spgt acrobatics/domain.pddl\
  acrobatics/p03.pddl\
  --translator manual\
  --graph\
  --goal="(Y(Y(Y(Y(Y(position=p0))))) & ((position=p4)S(position=p3)) ) & (up() = trueValue)"
```
produces the following:

![Graph of a strong-cyclic controller for a harder PPLTL objective in the acrobatics domain.](examples/acrobatics_p03_harder_ppltl/graph_default.png)

This essentially amounts to climbing up the ladder, and walking along the beam to position `4`. If at any time the agent fails, it walks back to position `0` and tries again.

## Design choices (current implementation)

SPGT normalises nondeterministic PDDL actions, then normally invokes
`translator-fond` to ground and compile the domain into SAS finite-domain
variables. SPGT loads SAS variables, initial values, actions, nondeterministic
outcomes and derived-variable definitions, and translates these into an ASP
instance for Clingo. Derived variables are flattened before regression.

The symbolic PPLTL goal compiler resolves grounded PDDL predicates using the
labels retained in the SAS translation. The `--keep-unimportant-variables`
translator setting is selected when a symbolic goal is provided, but does not
restore static or eliminated propositions. The old manual translator is still
available via `--translator manual` for benchmarking and compatibility.

Clingo synthesizes a strong or strong-cyclic controller using increasing node
bounds. Python regression is invoked through Clingo's grounding context, and
its structural cache can persist across node-size iterations. The regression
budget can be set with `--reg-depth` and debugged with `--debug-regression`.

The controller validator presently checks propositional state transitions and
outcome coverage. It **does not** independently validate temporal histories;
end-to-end temporal tests therefore verify that the solver produces a result,
not a separate proof of PPLTL satisfaction.

## Contributors

Simon Dowd - simon@anldowd.com
