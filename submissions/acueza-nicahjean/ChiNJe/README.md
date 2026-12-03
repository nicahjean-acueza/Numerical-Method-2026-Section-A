# Tokyo Tower Structural Solver
Python + PyQt6 desktop software. Numerical Solutions Lab, Civil Engineering, TUP Manila.

## Install

```bash
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

## Run

```bash
python -m gui.main_window
```

## Python 3.12 required

This project requires Python 3.12+.

### Create a virtual environment

```bash
py -3.12 -m venv .venv
```

### Activate the virtual environment

- Windows:
  ```powershell
  .venv\Scripts\Activate.ps1
  ```
- macOS/Linux:
  ```bash
  source .venv/bin/activate
  ```

### Install dependencies

```bash
pip install --upgrade pip
pip install --only-binary :all: -r requirements.txt
```

### Verify installation

```bash
python -c "import PyQt6, numpy, pandas; print('OK')"
```

### Run the application

```bash
python -m gui.main_window
```

## Directory layout

- `core/`   model, elements, linear algebra, solver, loads, combos (no Qt)
- `codes/`  wind.py, seismic.py (NSCP 2015) (no Qt)
- `reports/` calc PDF, drawings, poster, CSV (no Qt)
- `gui/`     PyQt6 windows, table models, 3D/2D views
- `tests/`   pytest + pytest-qt
- `models/`  saved models (JSON)
- `output/`  generated exports
- `docs/`    requirements, plans, assumptions, audits, code basis

## Conventions

- Internal units: N, m, Pa. Display units: kN, m, mm. Convert only at input and output.
- Global axes: right-handed, Z up, gravity = -Z.
- Method: direct stiffness, 6 DOF per node.
- Do not claim accuracy, capacity or construction-ready results.
