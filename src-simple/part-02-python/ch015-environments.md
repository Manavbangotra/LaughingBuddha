---
id: py-environments
number: 15
part: II
tier: focused
status: reviewed
requires: [py-functions-classes]
provides: [virtual-environment, dependency-resolution, lock-file,
           semantic-versioning, reproducibility-term, random-seed]
citations: [pep8]
---

## 1. Learning Objectives

After this chapter you will be able to:

1. Explain what a virtual environment is, and why keeping projects separate is
   not optional.
2. Explain why dependency resolution is truly hard, and what a resolver
   actually does.
3. Tell declared constraints apart from a lock file. Say why you need both.
4. Read and write a `pyproject.toml`.
5. Choose between the available toolchains, and justify your choice.
6. Lay out a project so that imports work from anywhere.
7. Make an ML experiment reproducible. List the sources of randomness that
   remain even then.

## 2. Why This Matters

"It works on my machine" is the oldest failure in software. Machine learning
has a worse version of it. A model's result depends on the code, the data, the
*hyperparameters* (settings you choose before training) *and* the library
versions. People forget to record that last one.

Small library changes can matter. A NumPy *minor release* (a small version
update) changes a default setting. A scikit-learn upgrade changes the stream of
random numbers it produces. A CUDA version bump (CUDA is the software layer for
NVIDIA GPUs) changes the order in which a *kernel* — a small GPU program — adds
numbers, which shifts the result by a few bits. Any of these can move your
result. None of them show up in your git history.

The real costs are worth naming. An experiment you cannot rerun is not a
result; it is just a story. A model you cannot rebuild becomes a problem the
moment it needs retraining. And when the environment where a model is deployed
differs from the one it was trained in, that is where the strangest bugs in
live systems hide ({{ch:ops-versioning}}).

There is also a plain practical reason. Sooner or later, two of your projects
will need different, clashing versions of the same library. Without
separation, installing one breaks the other.

> NOTE: This chapter's *concepts* last: isolation, resolution, locking,
> reproducibility. Its *tools* are the fastest-changing material in the book.
> So the chapter teaches the concepts first. It keeps specific tools inside
> {{sec:5-formal-explanation}}. That way the tools half can be replaced without
> disturbing the rest.

## 3. Prerequisites

You need {{ch:py-functions-classes}} for modules, packages and imports.

## 4. Intuitive Explanation

### 4.1 Isolation

If you install a package *system-wide*, it goes into one shared folder. Every
project sees the same version. Say project A needs `pandas 1.5` and project B
needs `pandas 2.2`. Then one of them is broken, and you only find out when you
import it.

A {{term:virtual-environment}} is a private copy of that folder for each
project. *Activating* it puts its `bin` folder first on `PATH`. (`PATH` is the
list of folders your shell searches for programs.) So `python` and `pip` now
point to the project's own copies. Anything you install lands in the project's
own `site-packages` folder.

That is the whole mechanism. It is a folder plus a change to `PATH`. There are
no containers, no virtual machines, nothing clever.

In plain words: it is like giving each project its own toolbox instead of
sharing one toolbox in the garage that everyone keeps rearranging.

```text
~/.venvs/project-a/          ~/.venvs/project-b/
  bin/python  ──────────┐      bin/python
  lib/site-packages/    │      lib/site-packages/
    pandas 1.5.3        │        pandas 2.2.3
    numpy 1.24.0        │        numpy 2.2.3
                        │
   PATH puts one of these first; that decides which `python` you get
```

### 4.2 Resolution is a search problem

Say you ask for `pandas` and `scikit-learn`. Each depends on `numpy`, but each
sets different limits on which version. The installer must find one version of
`numpy` that satisfies both. Then it must repeat this for every *transitive
dependency* — the dependencies of your dependencies, all the way down. And a
choice made for one package limits what is available for another.

This is a *constraint-satisfaction problem*: find choices that obey all the
rules at once. In general it is **NP-complete**. That is the name for a class
of problems where no known method is fast in every case. Real resolvers
*backtrack*: they try a choice, hit a dead end, and go back. On a large web of
dependencies they can take minutes. Or they can fail with a conflict that has
no solution at all.

Two things follow. First, resolution is slow. That is why a faster resolver was
a big enough improvement for the whole ecosystem to reorganise around it.
Second, resolution *gives different answers at different times*. Run the same
install six months later and new releases will have come out, so you may get
different versions. That second point is the reason lock files exist.

### 4.3 Constraints versus locks

These are different files doing different jobs. Mixing them up is the most
common mistake in this area.

{#tbl:constraints-vs-lock caption="Declared constraints and a lock file answer different questions. A project needs both."}

| | Declared constraints | Lock file |
|---|---|---|
| Lives in | `pyproject.toml` | `uv.lock`, `poetry.lock`, `requirements.txt` (pinned) |
| Says | "I need pandas 2.x" | "install exactly pandas 2.2.3, hash abc…" |
| Written by | a human | the resolver |
| Includes transitive deps | no | yes, every one |
| Purpose | express what you actually need | recreate an exact environment |
| Committed to git | yes | yes, for applications |

A `requirements.txt` that says `pandas>=2.0` is a constraint file pretending to
be a lock file. That is why environments *drift* — slowly change without anyone
noticing. A lock file pins the whole web of transitive dependencies. That is
often two hundred packages for a project that only asked for five.

In plain words: the constraints are your shopping list ("some bread"). The lock
file is the till receipt ("this exact loaf, this brand, this barcode").

> IMPORTANT: For a **library** you publish for others, keep the constraints
> loose. That lets your users resolve your library alongside their other
> dependencies. Do not commit a lock file. For an **application** or an
> experiment, pin versions tightly and commit the lock. Machine learning
> projects are almost always the second case.

## 5. Formal Explanation

### 5.1 Creating an environment

This is the standard-library way. It works everywhere and needs no extra
installation:

```bash {tier=C name=venv-stdlib}
python -m venv .venv                 # create
source .venv/bin/activate            # activate (Linux/macOS)
.venv\Scripts\activate               # activate (Windows)
python -m pip install pandas         # install into it
deactivate                           # leave
```

Two habits are worth adopting. Put the environment in `.venv` inside the
project, so it is obvious which project it belongs to. And add `.venv/` to
`.gitignore`. An environment is *build output* — something generated — not
source code.

> PRODUCTION TIP: Prefer `python -m pip install` to a bare `pip install`. The
> `-m` form guarantees that you use the pip that belongs to the Python you just
> ran. A bare `pip` may be a different one, found somewhere else on `PATH`.
> Many people install into the wrong environment and then wonder why the import
> fails. You can skip that experience.

### 5.2 `pyproject.toml`

This is the standard project *manifest*: the file that describes your project.
It replaces `setup.py`, `setup.cfg`, `requirements.txt`, and most of the
config files that individual tools used to need.

```toml {tier=C name=pyproject}
[project]
name = "my-ml-project"
version = "0.1.0"
requires-python = ">=3.12"
dependencies = [
    "numpy>=2.0,<3",
    "pandas>=2.2,<3",
    "scikit-learn>=1.5",
]

[project.optional-dependencies]
dev = ["pytest>=8", "ruff", "mypy"]

[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[tool.ruff]
line-length = 88

[tool.pytest.ini_options]
testpaths = ["tests"]
```

One file holds the project's details, its dependencies, its build settings and
its tool settings. Look at the version constraints. `>=2.0,<3` means "any 2.x".
That relies on {{term:semantic-versioning}}: the agreement that a change in the
first (*major*) version number signals a *breaking change*, one that can stop
old code working. It is a promise maintainers make, not a rule anything
enforces. It is broken often enough that you still need a lock file.

### 5.3 Toolchains

{#tbl:toolchains caption="Python environment toolchains as of 2026. The concepts are identical; they differ in speed, scope, and how much they do for you."}

| Tool | Scope | Notes |
|---|---|---|
| `venv` + `pip` | environments, installing | Standard library. Always available. No locking, no resolution guarantees. |
| `uv` | everything: Python versions, environments, resolution, locking, running | A single Rust binary. 10-100× faster than pip. {{maturity:EMERGING}} |
| `poetry` | environments, resolution, locking, publishing | Mature, slower, its own config dialect predating some standards. {{maturity:MATURE}} |
| `conda` / `mamba` | environments including non-Python binaries | Handles CUDA, MKL, compilers. Heavier. Its niche is real. {{maturity:MATURE}} |

For a new project in 2026, `uv` is the recommendation:

```bash {tier=C name=uv-workflow}
uv init my-project            # create pyproject.toml and a project skeleton
uv add pandas scikit-learn    # add deps, resolve, install, update the lock
uv add --dev pytest ruff      # development-only dependencies
uv run python train.py        # run inside the environment, no activation
uv sync                       # recreate the environment exactly from the lock
```

`uv sync` is the important command. Given `uv.lock`, it rebuilds the exact same
environment, byte for byte, on another machine.

> WARNING: `uv` is labelled {{maturity:EMERGING}} on purpose. Most new projects
> use it, and it really is better. But it is young. The previous three
> "obvious" answers to this problem also seemed obvious at the time. Learn
> what the tool *does* — resolve, lock, sync. Then switching tools costs you an
> afternoon, not a whole new education. The `venv` and `pip` route is not going
> away. It is in the standard library, and every existing project uses it.

**`conda` deserves its place.** It installs programs that are not Python —
CUDA toolkits, MKL (a fast maths library), compilers. pip cannot do that. If
your GPU setup needs it, use it. For everything in this book up to
{{part:23}}, it is more than you need.

### 5.4 Project layout

```text
my-ml-project/
├── pyproject.toml
├── uv.lock                  ← committed
├── README.md
├── .gitignore               ← .venv/, __pycache__/, data/, *.ipynb_checkpoints
├── src/
│   └── my_project/
│       ├── __init__.py
│       ├── data.py
│       ├── features.py
│       └── train.py
├── tests/
│   └── test_features.py
├── notebooks/               ← exploration only; nothing imports from here
├── data/                    ← gitignored; tracked separately (Chapter 206)
└── configs/
```

The `src/` layout is better than putting the package at the top level of the
project. With `src/`, you can only import the package after it has been
*installed*, usually with `pip install -e .` or `uv sync`. That forces you to
notice a missing dependency or a broken package setup straight away. Otherwise
you only find out when someone else downloads (*clones*) the repository.

> PRODUCTION TIP: Never edit `sys.path` to make imports work. Needing to do so
> is a sign that the project has not been packaged. And it fails in different
> ways in notebooks, in tests, and in production. Install the package instead.
> An *editable install* (`pip install -e .`) points at your working folder, so
> your edits take effect without reinstalling.

### 5.5 Reproducibility

{{term:reproducibility-term}} — getting the same result when you run it again —
needs more than a lock file in machine learning. You must control six things:

1. **Code** — the git commit.
2. **Dependencies** — the lock file.
3. **Python and system libraries** — written down, or packed in a container.
4. **Data** — versioned, or identified by a hash of its contents
   ({{ch:ops-versioning}}).
5. **Configuration** — the hyperparameters, recorded with the run.
6. **Randomness** — a fixed {{term:random-seed}} for every random-number
   generator involved. (A seed is the starting value that makes a "random"
   sequence repeat exactly.)

People usually only half-do point 6. There are often several separate
random-number generators: Python's `random`, NumPy's, the framework's, and one
for each worker in the data loader. Seeding one does not seed the others.

```python {tier=C name=seeding}
import os, random
import numpy as np

def seed_everything(seed: int = 42) -> None:
    os.environ["PYTHONHASHSEED"] = str(seed)
    random.seed(seed)
    np.random.seed(seed)
    # torch.manual_seed(seed); torch.cuda.manual_seed_all(seed)
```

> WARNING: Even with every seed fixed, GPU results are often not identical
> bit for bit between runs. Many CUDA kernels use *atomic accumulation*: many
> threads add into one total, in whatever order they happen to finish. And
> floating-point addition is not *associative* — adding in a different order
> can give a slightly different answer. Frameworks offer a *deterministic
> mode* that forces slower kernels that add in a fixed order. Expect to lose
> some *throughput* (work done per second). Decide on purpose whether you need
> results identical to the last bit, or only results that agree statistically
> ({{ch:mle-reproducibility}}).

## 6. Mathematical Foundation

### 6.1 Why resolution is hard

Let us state the problem formally. Let $P$ be the set of packages, and $V_p$
the versions available for package $p$. A solution picks at most one version
for each package. It must satisfy every constraint that comes with every
chosen version.

The tricky part is that **the constraints depend on the choices**. Choosing
`pandas 2.2.3` brings in its requirement `numpy>=1.26`. Choosing
`pandas 1.5.3` brings in a different one. You do not know the full set of
constraints in advance. You discover it as the search goes on.

This problem is equivalent to *boolean satisfiability* (SAT): finding
true/false values that make a logical formula true. So it is NP-complete. The
number of possible combinations is

$$
\prod_{p \in P}\big(\lvert V_p \rvert + 1\big)
$$ (eq:resolution-space)

where the $+1$ allows for leaving out an optional package. Take 200 transitive
dependencies, each with 50 released versions on average. That gives $51^{200}$
combinations — a number with 341 digits. For comparison, the number of atoms in
the visible universe has only about eighty digits.

Real resolvers do not try every combination. They use backtracking with
*conflict-driven clause learning*, just as SAT solvers do. When they hit a
conflict, they work out a rule that explains it. They then use that rule to
skip large parts of the search. Here is what you will notice in practice.
Resolution is sometimes slow. Error messages are sometimes long chains of
"because X requires Y which requires Z". And some sets of requirements truly
have no solution.

> MATH NOTE: This also explains why installing packages one at a time can
> trap you in a state that one combined resolution would have avoided. Each
> `pip install` works around what is already installed. It does not re-solve
> the whole problem. So an early choice can block a later one. Declare all
> your dependencies together, and let the resolver see the whole problem.

### 6.2 What semantic versioning promises

Under {{term:semantic-versioning}}, a version is written `MAJOR.MINOR.PATCH`:

$$
\text{MAJOR} \uparrow \;\Rightarrow\; \text{breaking change}
$$
$$
\text{MINOR} \uparrow \;\Rightarrow\; \text{backward-compatible addition}
$$
$$
\text{PATCH} \uparrow \;\Rightarrow\; \text{backward-compatible fix}
$$

So the constraint `>=2.2,<3` means "any release I should be compatible with".

Two problems stop this from being enough on its own. First, it is a **social
convention**, not a technical guarantee. Maintainers break it, sometimes by
accident. Second, "breaking" is judged from the maintainer's point of view.
Say a bug fix changes a floating-point result in the sixteenth digit. By their
standards that is a patch release. But it can change your model's output.

That gap between the promise and reality is exactly the space a lock file
fills.

### 6.3 Costing reproducibility

Here is what each level of care buys you, and what it costs:

{#tbl:reproducibility-levels caption="Levels of reproducibility. Most research code sits at level 1 and reports results as though it were at level 4."}

| Level | Controls | Recreates | Cost |
|---|---|---|---|
| 0 | nothing | nothing | none |
| 1 | code (git) | the logic | none |
| 2 | + lock file | the environment | minutes to set up |
| 3 | + seeds | the exact run, on CPU | a few lines |
| 4 | + deterministic kernels | the exact run, on GPU | 10-30% throughput |
| 5 | + container image | the whole system | build and registry overhead |

Level 3 is the right default for research. Level 4 is worth it when you are
tracking down a difference between runs, or certifying a result. Level 5 is
what production needs ({{ch:inf-kubernetes}}).

To be honest about it: most published machine-learning results sit at level 1.
Yet they are reported with a precision that would need level 4. In plain
words: people quote results to three decimal places when they could not get
the same first decimal place again.

## 7. Implementation

```python {tier=A name=environment-inspection}
"""Inspecting an environment, and demonstrating what reproducibility requires.

Everything here runs against the environment actually executing it — the same
introspection you should record with every experiment.
"""
import hashlib
import importlib.metadata as md
import json
import os
import platform
import random
import subprocess
import sys

import numpy as np

# --- where am I running? -----------------------------------------------------
print("=" * 66)
print("environment")
print("=" * 66)
print(f"python executable : {sys.executable}")
print(f"python version    : {sys.version.split()[0]}")
print(f"platform          : {platform.platform()}")
print(f"in a virtualenv   : {sys.prefix != sys.base_prefix}")
print(f"site-packages     : "
      f"{[p for p in sys.path if 'site-packages' in p][:1]}")

# --- what is installed? ------------------------------------------------------
interesting = ["numpy", "pandas", "scipy", "scikit-learn", "matplotlib",
               "torch", "pytest"]
print(f"\n{'package':<16} {'version':>12}")
installed = {}
for name in interesting:
    try:
        v = md.version(name)
        installed[name] = v
    except md.PackageNotFoundError:
        v = "not installed"
    print(f"{name:<16} {v:>12}")

print(f"\ntotal distributions installed: "
      f"{len(list(md.distributions()))}")

# --- a dependency graph is bigger than you declared -------------------------
def requirements_of(pkg):
    try:
        return md.requires(pkg) or []
    except md.PackageNotFoundError:
        return []


print(f"\ndirect requirements of pandas:")
for req in requirements_of("pandas")[:6]:
    print(f"  {req}")
print("  ...each of which has its own, transitively — which is what a")
print("  resolver must satisfy simultaneously (eq. 15.1).")

# --- an environment fingerprint you can record with a run -------------------
def environment_fingerprint() -> dict:
    """Everything needed to explain a result, minus the data."""
    dists = sorted(
        (d.metadata["Name"], d.version)
        for d in md.distributions()
        if d.metadata["Name"]
    )
    blob = json.dumps(dists, sort_keys=True).encode()
    return {
        "python": sys.version.split()[0],
        "platform": platform.platform(),
        "n_packages": len(dists),
        "env_hash": hashlib.sha256(blob).hexdigest()[:16],
    }


fp = environment_fingerprint()
print(f"\nfingerprint to store alongside every experiment:")
for k, v in fp.items():
    print(f"  {k:<12} {v}")
print("Two runs with different env_hash values are not comparable.")

# --- seeding: one generator is not all of them -------------------------------
print("\n" + "=" * 66)
print("reproducibility: seeding every generator, not just one")
print("=" * 66)


def partial_seed(seed=42):
    random.seed(seed)                 # only stdlib random


def seed_everything(seed=42):
    os.environ["PYTHONHASHSEED"] = str(seed)
    random.seed(seed)
    np.random.seed(seed)              # legacy global NumPy state
    return np.random.default_rng(seed)   # and a modern explicit generator


def draw():
    return (round(random.random(), 6),
            round(float(np.random.random()), 6))


partial_seed(); a = draw()
partial_seed(); b = draw()
print(f"seeding only random: {a} then {b}")
print(f"  stdlib matches: {a[0] == b[0]}, numpy matches: {a[1] == b[1]}"
      "   <- numpy drifted")

seed_everything(); c = draw()
seed_everything(); d = draw()
print(f"seeding both       : {c} then {d}")
print(f"  stdlib matches: {c[0] == d[0]}, numpy matches: {c[1] == d[1]}")
assert c == d

# --- prefer an explicit Generator to the global legacy state ----------------
print("\nglobal np.random.seed sets hidden process-wide state; a Generator")
print("is explicit and cannot be disturbed by a library you called:")
rng1 = np.random.default_rng(7)
rng2 = np.random.default_rng(7)
print(f"  rng1: {np.round(rng1.normal(size=3), 4)}")
np.random.seed(999)                   # a library does this behind your back
print(f"  rng2: {np.round(rng2.normal(size=3), 4)}   <- unaffected")

# --- floating-point non-associativity, the root of GPU nondeterminism -------
print("\n" + "=" * 66)
print("why fixed seeds are still not bit-identical on a GPU")
print("=" * 66)
rng = np.random.default_rng(0)
vals = rng.normal(size=100_000).astype(np.float32)
forward = np.float32(0.0)
for v in vals:
    forward += v
backward = np.float32(0.0)
for v in vals[::-1]:
    backward += v
print(f"summing forwards : {forward:.10f}")
print(f"summing backwards: {backward:.10f}")
print(f"identical        : {forward == backward}")
print("Floating-point addition is not associative. GPU kernels accumulate in")
print("a thread-scheduling-dependent order, so the sum differs run to run —")
print("with every seed fixed. Deterministic mode forces an order, and costs")
print("throughput.")

# --- what pip freeze gives you, and what it does not -------------------------
print("\n" + "=" * 66)
print("pinned list vs lock file")
print("=" * 66)
out = subprocess.run([sys.executable, "-m", "pip", "freeze"],
                     capture_output=True, text=True, timeout=120)
lines = [l for l in out.stdout.splitlines() if l and not l.startswith("-e")]
print(f"pip freeze lists {len(lines)} pinned packages, e.g.:")
for line in lines[:4]:
    print(f"  {line}")
print("\nThis pins versions but records no hashes, no resolution metadata,")
print("and no marker for which packages you actually asked for. A real lock")
print("file records all three, which is what makes `sync` exact.")
```

## 8. Practical Example

Setting up a project properly takes ten minutes, once, and saves days later.
The example below builds one from start to finish in a temporary folder, and
checks that it works.

```python {tier=A name=project-scaffold}
"""Scaffold a correctly-structured project and prove the layout works.

Creates the src/ layout of section 5.4, installs the package into the current
environment in editable mode, and imports it — demonstrating why the src/
layout catches packaging mistakes that a flat layout hides.
"""
import subprocess
import sys
import tempfile
import textwrap
from pathlib import Path

root = Path(tempfile.mkdtemp(prefix="scaffold-"))
pkg = root / "src" / "demo_project"
pkg.mkdir(parents=True)
(root / "tests").mkdir()

# --- pyproject.toml: the single manifest ------------------------------------
(root / "pyproject.toml").write_text(textwrap.dedent("""
    [project]
    name = "demo-project"
    version = "0.1.0"
    requires-python = ">=3.10"
    dependencies = ["numpy>=1.24"]

    [project.optional-dependencies]
    dev = ["pytest>=8"]

    [build-system]
    requires = ["setuptools>=68"]
    build-backend = "setuptools.build_meta"

    [tool.setuptools.packages.find]
    where = ["src"]
""").lstrip())

(pkg / "__init__.py").write_text('__version__ = "0.1.0"\n')
(pkg / "features.py").write_text(textwrap.dedent('''
    """A pure transformation — trivially testable (Chapter 14)."""
    import numpy as np


    def standardise(x: np.ndarray) -> np.ndarray:
        """Centre and scale to unit variance."""
        x = np.asarray(x, dtype=float)
        std = x.std()
        return (x - x.mean()) / (std if std else 1.0)
''').lstrip())

(root / "tests" / "test_features.py").write_text(textwrap.dedent('''
    import numpy as np
    from demo_project.features import standardise


    def test_standardise_gives_zero_mean_unit_variance():
        out = standardise([1.0, 2.0, 3.0, 4.0])
        assert np.isclose(out.mean(), 0.0)
        assert np.isclose(out.std(), 1.0)


    def test_standardise_handles_constant_input():
        out = standardise([5.0, 5.0, 5.0])
        assert np.allclose(out, 0.0)
''').lstrip())

(root / ".gitignore").write_text(".venv/\n__pycache__/\n*.egg-info/\ndata/\n")

print("created project:")
for p in sorted(root.rglob("*")):
    if "__pycache__" not in str(p) and "egg-info" not in str(p):
        print(f"  {p.relative_to(root)}")

# --- the src/ layout means the package is NOT importable until installed ----
probe = [sys.executable, "-c", "import demo_project; print('imported')"]
before = subprocess.run(probe, cwd=root, capture_output=True, text=True)
print(f"\nimport from the project root BEFORE installing: "
      f"{'succeeded' if before.returncode == 0 else 'failed (as intended)'}")
print("  With a flat layout this would have succeeded by accident, hiding a")
print("  packaging error until someone else cloned the repository.")

# --- install it, editable ----------------------------------------------------
install = subprocess.run(
    [sys.executable, "-m", "pip", "install", "-e", ".", "--no-deps", "-q"],
    cwd=root, capture_output=True, text=True, timeout=600)
print(f"\neditable install: {'ok' if install.returncode == 0 else 'FAILED'}")
if install.returncode != 0:
    print(install.stderr[-500:])

after = subprocess.run(probe, cwd=root, capture_output=True, text=True)
print(f"import after installing: {after.stdout.strip() or after.stderr[-200:]}")

# --- and now the tests run from anywhere, not just the project root ---------
tests = subprocess.run([sys.executable, "-m", "pytest", str(root / "tests"),
                        "-q", "--no-header"],
                       cwd=tempfile.gettempdir(), capture_output=True,
                       text=True, timeout=600)
print(f"\npytest run from a DIFFERENT directory:")
print("  " + "\n  ".join(tests.stdout.strip().splitlines()[-3:]))

# --- editable means edits take effect without reinstalling ------------------
(pkg / "features.py").write_text(
    (pkg / "features.py").read_text().replace('"""Centre and scale to unit variance."""',
                                              '"""EDITED docstring."""'))
check = subprocess.run(
    [sys.executable, "-c",
     "from demo_project.features import standardise; print(standardise.__doc__)"],
    cwd=tempfile.gettempdir(), capture_output=True, text=True)
print(f"\nafter editing the source, with no reinstall: {check.stdout.strip()!r}")

# --- clean up ----------------------------------------------------------------
subprocess.run([sys.executable, "-m", "pip", "uninstall", "-y", "-q",
                "demo-project"], capture_output=True, timeout=300)
import shutil
shutil.rmtree(root, ignore_errors=True)
print("\nuninstalled and cleaned up.")
```

## 9. Common Mistakes

**Installing into the system Python.** It breaks other projects, and sometimes
the operating system's own tools. Always use an environment.

**Committing `.venv/`.** It is build output. It is large. And it only works on
one kind of operating system.

**Treating a `requirements.txt` with `>=` as a lock file.** It pins nothing.
Environments drift without anyone noticing.

**Not committing the lock file for an application.** Then nobody, including
future you, can rebuild the environment.

**Committing a lock file for a published library.** It forces your choices
onto users who have their own constraints.

**Using bare `pip` instead of `python -m pip`.** You may install into a
different environment from the one you think.

**Editing `sys.path` to fix imports.** Install the package instead.

**Seeding only one generator.** Python's `random`, NumPy's global state, an
explicit `Generator`, and the framework's generator are all separate.

**Using `np.random.seed` rather than an explicit `Generator`.** The global
state is shared by the whole process. Any library you call can disturb it.

**Assuming fixed seeds give identical GPU results.** They do not, for the
floating-point reason shown in {{sec:7-implementation}}.

**Installing packages one at a time and expecting a consistent result.** Each
install works around the current state, not the whole problem.

## 10. Connection to Previous Chapters

{{ch:py-functions-classes}} covered modules and imports. This chapter packages
them so those imports work from anywhere. {{ch:py-fundamentals}} noted that data
pipelines must be reproducible. {{sec:5-formal-explanation}} lists what that
really takes.

{{ch:math-inference}} shows why reproducibility matters more than it seems.
Comparing two runs is a statistical claim. If the environments differ, the
comparison has an uncontrolled variable in it — a difference you did not plan
and cannot account for.

Looking ahead within Part II: {{ch:py-engineering}} adds testing, linting and
type checking. All of these are configured in the same `pyproject.toml`.

Beyond Part II: {{ch:mle-reproducibility}} extends this to tracking experiments
and versioning datasets. {{ch:ops-versioning}} extends it to versioning models
and data in production. {{ch:inf-kubernetes}} covers containers, which are
level 5 of {{tbl:reproducibility-levels}}.

The code style throughout follows {{cite:pep8}}.

## 11. Exercises

**Beginner**

1. Create a virtual environment, activate it, and install `numpy`. Use
   `sys.prefix` to check that you are inside it.
2. Write a minimal `pyproject.toml` that declares one dependency and requires
   Python 3.12 or newer.
3. Explain the difference between `pandas>=2.0` and `pandas==2.2.3`.
4. What belongs in `.gitignore` for a Python ML project? List six entries and
   justify each one.
5. Why is `python -m pip install` safer than `pip install`?

**Intermediate**

6. Given the constraints `A>=1.0`, `A<2.0` and `A==1.5`, is there a solution?
   Now add `A>1.5`.
7. Explain why installing packages one at a time can reach a state that a
   single resolution would have avoided.
8. Write `seed_everything`. It should cover `random`, NumPy and — if
   installed — PyTorch. Show that it works.
9. Explain the advantage of the `src/` layout over a flat one. Give a concrete
   failure that the flat layout hides.
10. A colleague's results differ from yours on the same code and data. List
    six possible causes, in the order you would check them.
11. When should you commit a lock file, and when should you not?

**Advanced**

12. Explain why dependency resolution is NP-complete by sketching a
    *reduction* from SAT — a way to turn any SAT problem into a resolution
    problem.
13. Semantic versioning is a social convention. Describe a realistic case where
    a patch release changes an ML result. Explain how a lock file helps.
14. Design a scheme that records everything needed to reproduce an experiment.
    Say what you would store, where, and what you would choose not to store.
15. Explain why deterministic GPU kernels cost throughput. Use the
    associativity result in {{sec:7-implementation}}.

**Implementation**

16. Set up a project with the `src/` layout and install it in editable mode.
    Write a test that imports it. Check that the test runs from outside the
    project folder.
17. Write a script that produces a JSON *environment fingerprint*: Python
    version, platform, all package versions, and the git commit. Attach it to
    a run.
18. Write a function that compares two fingerprints and reports exactly which
    packages differ.
19. Show by experiment that `np.random.seed` is shared across the whole
    process: make one function disturb another's random stream. Then show that
    `default_rng` is not affected.

**Reasoning**

20. Most published ML results are not reproducible at level 4 of
    {{tbl:reproducibility-levels}}. Is that acceptable? Treat research and
    production separately.
21. `uv` is faster and better than what came before, and it is also young. How
    should a team decide whether to adopt a tool in that position?

## 12. Chapter Summary

A virtual environment is a package folder for one project. You select it by
putting its `bin` first on `PATH`. Isolation is not optional: sooner or later
two projects will need clashing versions of the same library.

Dependency resolution is a constraint-satisfaction problem. It is equivalent to
SAT and so NP-complete. On top of that, the constraints are only discovered as
choices are made. That is why resolvers are slow, why their error messages are
long, and why installing packages one at a time can reach a state that a
single resolution would have avoided.

Declared constraints and a lock file are different things. Constraints say
what you need. A lock file records the exact resolved set of packages, with
hashes, so you can rebuild an environment exactly. Applications commit both.
Published libraries commit only the constraints.

`pyproject.toml` is the standard manifest. One file holds the project's
details, dependencies, build settings and tool settings. Toolchains differ in
speed and scope, but they all carry out the same concepts. `uv` is currently
the fastest and most complete. It is also young, so treat it as one way of
carrying out the concepts, not as the concepts themselves.

The `src/` layout forces you to install the package before you can import it.
That brings packaging errors to light straight away, not when someone else
clones the repository.

Reproducibility needs six things: code, dependencies, interpreter, data,
configuration, and seeds. Seeding one generator does not seed them all. Even
then, GPU results are often not identical bit for bit. Floating-point addition
is not associative, and the order in which kernels add numbers depends on how
threads are scheduled. Deterministic mode fixes this, and it costs throughput.
