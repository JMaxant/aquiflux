# Development setup

How to get a working development environment for `aquiflux`. The reasons behind this setup are in
[ADR 0003](adr/0003-native-python-with-uv-services-in-docker.md): Python runs natively through
uv, backing services run in Docker Compose.

## Prerequisites

- [uv](https://docs.astral.sh/uv/getting-started/installation/): manages the Python version
  (pinned in `.python-version`), the virtualenv and the dependencies (pinned in `uv.lock`).
  No system Python is needed.
- [Task](https://taskfile.dev): runs the everyday commands defined in `Taskfile.dist.yml`.
- [Docker](https://docs.docker.com/get-docker/) with Compose: needed from phase 2, for
  PostgreSQL.
- An editor that reads [EditorConfig](https://editorconfig.org) (JetBrains IDEs do it natively).

## First setup

```sh
git clone https://github.com/JMaxant/aquiflux aquiflux
cd aquiflux
task init   # creates .venv and installs every dependency, dev tools included
task qa     # checks that everything is green
```

`task init` runs `uv sync --locked`: uv downloads the Python version from `.python-version` if
needed, creates `.venv/` in the project, and installs the exact versions from `uv.lock`. The
project itself is installed in editable mode, so `import aquiflux` works from tests and from the
IDE without any `PYTHONPATH` tweak.

## Everyday commands

Every Python tool runs through `uv run --locked`, so it uses the versions pinned in `uv.lock`.

| Command     | What it does                                                    |
|-------------|-----------------------------------------------------------------|
| `task qa`   | Every check, fail-fast: format check, lint (ruff, mypy), tests |
| `task fix`  | Applies ruff lint fixes and formatting                         |
| `task test` | Runs the test suite (pytest); extra pytest options go after `--`, e.g. `task test -- -v -k station` |
| `task lint` | Runs ruff and mypy                                             |
| `task fmt`  | Checks formatting without changing files                       |
| `task sync` | Reinstalls dependencies from `uv.lock`                         |

`task --list` shows every task. Check tasks never modify files; `*:fix` tasks do.

To add a dependency, use uv rather than editing `pyproject.toml` by hand, so `uv.lock` stays in
sync:

```sh
uv add httpx          # runtime dependency
uv add --dev pytest   # development tool (dependency group "dev")
```

## IDE: PyCharm

The free edition of PyCharm is enough: a local virtualenv, the debugger and the pytest runner
are all included. No Docker interpreter is needed, since Python runs natively (ADR 0003).
The `.idea/` folder is not committed, so each step below has to be done once per clone.

Run `task init` first, so `.venv/` exists before the IDE looks for it.

### Interpreter

1. *Settings → Project: aquiflux → Python Interpreter → Add Interpreter → Add Local
   Interpreter*.
2. Choose *Select existing* and point it at `<project>/.venv/bin/python`.
3. Check that the package list shows the dev tools (`pytest`, `mypy`, `ruff`).

PyCharm usually detects `.venv/` on its own when the project is opened; in that case, only
check that the selected interpreter is the project's `.venv`, not a system Python.

### Project structure

The code uses a `src/` layout. In *Settings → Project: aquiflux → Project Structure*:

- mark `src/` as *Sources*;
- mark `tests/` as *Tests*;
- mark `.venv/` as *Excluded*, so its files do not show up in searches.

### Tests and debugger

1. *Settings → Tools → Python Integrated Tools → Testing → Default test runner*: `pytest`.
2. Open a test file and click the green arrow next to a test function: *Run* or *Debug*.

pytest reads its options from `[tool.pytest.ini_options]` in `pyproject.toml`, so the IDE and
`task test` behave the same way. To debug, set a breakpoint in the gutter and use *Debug*
instead of *Run*.

### Ruff and mypy in the editor

PyCharm's own inspections do not replace ruff and mypy: `task qa` (and CI) remains the
reference. To see their errors while typing:

- **Ruff**: use PyCharm's Ruff integration, or the *Ruff* plugin from the JetBrains Marketplace
  on versions without it. Enable formatting on save if you want `ruff format` applied
  automatically.
- **mypy**: install the *Mypy* plugin from the JetBrains Marketplace.

For both tools, point the executable at the project's virtualenv (`.venv/bin/ruff`,
`.venv/bin/mypy`), not at a global installation or a version bundled with a plugin. The
versions pinned in `uv.lock` are the ones CI uses; another version can report different errors.
Both tools read their configuration from `pyproject.toml`, so there is nothing else to set.

If a tool does not show up in the editor, run `task lint` in the terminal.

### Checking the setup

- *Go to definition* (Ctrl+B / Cmd+B) on `import pytest` in `tests/test_aquiflux.py` opens the
  source in `.venv/lib/python3.14/site-packages/`.
- The test in `tests/test_aquiflux.py` runs and stops on a breakpoint in debug mode.
- Adding an unused import or a wrong type annotation shows a ruff or mypy warning in the editor.

## Backing services

From phase 2: starting and stopping PostgreSQL (and later Elasticsearch) with Docker Compose,
through Task.
