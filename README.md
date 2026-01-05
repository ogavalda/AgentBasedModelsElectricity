# Energy Community game theory Model

## Summary

The energy communities game theory model combines several developments:
* Detailed hourly calculation of PV production using latitude and longitude
* Detailed balance between consumption and generation
* Detailed individual economic calculation of investment, operation and life cycle costs
* Detailed CO2 calculation of the savings 
## Installation

To install the dependencies use pip and the requirements.txt in this directory. e.g.

```
    $ pip install -r requirements.txt
```

## How to Run

To run the model interactively, run ``mesa runserver`` in this directory. e.g.

```
    $ mesa runserver
```

Then open your browser to [http://127.0.0.1:8521/](http://127.0.0.1:8521/) and press Reset, then Run.

To view and run some example model analyses, launch the IPython Notebook and open ``analysis.ipynb``. Visualizing the analysis also requires [matplotlib](http://matplotlib.org/).

## How to Run without the GUI

To run the model with the grid displayed as an ASCII text, run `python run_ascii.py` in this directory.

## UML diagram generation

We provide a lightweight script that parses the main modules and generates a Mermaid class diagram.

- Generate Mermaid UML:

```
python scripts/generate_uml.py
```

This writes docs/uml.mmd. Open https://mermaid.live and paste the file content to visualize the diagram.

Targets by default:
- Integrated_code.py
- main_int.py

You can add more files by editing scripts/generate_uml.py.

## Performance profiling and faster runs

Heavy I/O and data frame churn can slow the simulation for long horizons. Use the profiling script and optional runtime flags to accelerate development runs.

### Profile the run

```
# PowerShell examples
$env:EC_ITERATIONS = 5; $env:EC_SKIP_IO = '1'; python scripts/profile_main_int.py
```

This produces under output/:
- profile.prof (raw cProfile data)
- profile_top.txt (top functions by cumulative time)

Open profile_top.txt to see hotspots. You can also visualize profile.prof with tools like snakeviz.

### Optional fast-run flags for main_int.py

main_int.py now supports environment variables that do not change default behavior but can speed up test runs:

- EC_ITERATIONS: integer, number of iterations; default 30. Example: `EC_ITERATIONS=5` for quick checks.
- EC_SKIP_IO: '1' to skip per-run Excel/CSV output; default '0'. Skipping I/O speeds up runs dramatically.
- EC_WRITE_EVERY: integer N; if >0, writes one Excel sheet every N iterations instead of every iteration; default 0 (defer write until end).

Example (PowerShell):

```
$env:EC_ITERATIONS = 20
$env:EC_WRITE_EVERY = 10
python main_int.py
```

### Likely hotspots and mitigation options

- Per-iteration Excel writes in a tight loop. Mitigation: use EC_SKIP_IO=1 during calibration/profiling or write every N iterations via EC_WRITE_EVERY.
- Repeated DataFrame/Series wrapping (`pd.DataFrame(series)` within loops). Mitigation: reuse data structures when possible; only wrap once at the end if needed.
- Long Python loops in the battery dispatch (FixedCoefficientSelfConsumption) and agent neighbor scans. Potential future work: vectorize parts of the hourly loop or use NumPy arrays; cache neighbor lists; reduce repeated property access in inner loops.
- Plotting during runs (if enabled) can be slow. Keep plotting commented or guarded under a debug flag.

These mitigations keep default scientific results intact while providing a faster developer workflow.

## Files

* ``run.py``: Launches a model visualization server.
* ``run_ascii.py``: Run the model in text mode.
* ``schelling.py``: Contains the agent class, and the overall model class.
* ``server.py``: Defines classes for visualizing the model in the browser via Mesa's modular server, and instantiates a visualization server.
* ``analysis.ipynb``: Notebook demonstrating how to run experiments and parameter sweeps on the model.

## Further Reading

Schelling's original paper describing the model:

[Schelling, Thomas C. Dynamic Models of Segregation. Journal of Mathematical Sociology. 1971, Vol. 1, pp 143-186.](https://www.stat.berkeley.edu/~aldous/157/Papers/Schelling_Seg_Models.pdf)

An interactive, browser-based explanation and implementation:

[Parable of the Polygons](http://ncase.me/polygons/), by Vi Hart and Nicky Case.
