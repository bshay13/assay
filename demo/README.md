# Demo assets

`gate-demo.sh` runs the commit gate in a throwaway repo: an agent commits auth
code with no security review, the hook refuses, and the explicit
`Security-Review: skipped` trailer is the recorded way through. The top-level
README quotes its real output. `render_gif.py` replays that output as `assay.gif` using only Pillow, and
`demo.tape` does the same with [vhs](https://github.com/charmbracelet/vhs) if you prefer a
real terminal recording.

## Recording

Captured with [vhs](https://github.com/charmbracelet/vhs), which renders a
terminal session from a declarative tape file.

```bash
# install vhs (macOS): brew install vhs
vhs demo/demo.tape          # writes demo/assay.gif
```

Run it from the repo root so `uv run pytest` resolves the project. Tune the
`Sleep` durations to your machine's `uv` startup latency before the final
capture.

## A live /assay recording

To add a GIF of the interactive `/assay` pipeline itself, record a real session
with [asciinema](https://asciinema.org/) (which captures interactive input
cleanly) and convert with [agg](https://github.com/asciinema/agg):

```bash
asciinema rec demo/assay.cast   # run /assay inside, then exit
agg demo/assay.cast demo/assay.gif
```
