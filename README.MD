How to run Pathwise

The developer path is a Python virtual environment and `python main.py`. The public site is https://randomse.github.io/Pathwise/ . Pathwise does not send email.

Pathwise is built with Python and Arcade. To get started, set up a clean environment and install dependencies.

1. Create a Virtual Environment 
It's best practice to isolate dependencies in a virtual environment.
Windows: (command prompt / terminal) python -m venv venv
MacOS/Linux: (bash/zsh) python3 -m venv venv

2. Activate the Virtual Environment
Windows: Open a new command prompt at the project's root directory. Then, run venv\Scripts\activate
MacOS/Linux: Open a new bash/zsh at the project's root directory. Then,  run source venv/bin/activate
If successful, your terminal prompt will show (venv) before the path.

3. Install Dependencies
From the project root with the venv activated: `pip install -r requirements.txt`

- **Python 3.14:** may need `pip install "Pillow>=11.3.0"` before installing Arcade.
- **Python 3.12-3.13:** `pip install -r requirements.txt` is usually sufficient.

Use Python 3.9+ (3.12 is the primary tested target).

4. Run Pathwise
In the same OS-specific terminal opened in step 2, run `python main.py` (or `python pathwise_window.py`).

**Candidate (default):** the app opens on the play screen. No secrets file is required. Paste or type an optional seed, then **Play set seed** or **Play random seed** (empty field). **Ctrl+V** pastes into the seed field.

**Share code:** on the public site a recruiter builds a code for rounds, difficulty, and modifiers, plus their email. A candidate pastes that code, enters a name, and plays. An empty seed is one random round and does not ask for a name. When the session ends, the browser downloads `pathwise-results.html`. If the code included an email, a second button opens a mail draft in the candidate's own mail program. The site does not send mail, and `python main.py` does not send mail. A local run still writes `logs_dashboard.html`.

Cross roads without hitting cars; reach the goal before time runs out. With **more than one round**, each round uses a derived map from the same session seed and gets harder (faster traffic, denser spawns, tighter lights).

**Scripted seed pin:** `set PATHWISE_SEED=12345` (Windows) still pins map generation for scripted runs and is recorded in `logs.json` (`session_seed`, `seed_source`, `pathwise_seed_env`). Candidate quick play with an empty seed does **not** use `PATHWISE_SEED`; it rolls random instead. **Adaptive maps:** when neither a typed seed nor `PATHWISE_SEED` fixes a seed, map layout tunes from the prior session in `logs.json`.

5. View Recruiter Analytics
After each run, Pathwise writes `logs.json` (decision sequence, hesitation events, heatmap samples) and auto-generates `logs_dashboard.html`.
**Car motion diagnostics:** abnormal traffic events (backward movement, 10s+ stalls) append to `car_diagnostics.jsonl`: share this file when reporting car AI bugs.
Open the HTML file in a browser to see a **game-derived session profile** (independent in-game trait bars, role **target similarity**, and a cosmetic session-flavor badge) plus a **frame-by-frame replay** (roads, cars, traffic lights, player) with a scrubber and jump-to-decision markers.

Scoring is three-layer and face-valid only: (1) continuous in-game trait dimensions, (2) cosmetic archetype labels for the game UI, (3) weighted distance to a versioned in-repo role catalog (`ROLE_CATALOG_VERSION`). Catalog targets are directional-band midpoints (unvalidated priors), not criterion-fitted. Role similarity is omitted when measured catalog weight is below 0.50 coverage. Decision tempo uses curb `commit_latency_s` (or a motor-adjusted residual), not raw approach-to-cross time. Operational definitions live in `analytics/validity_register.py` and `docs/PSYCHOMETRICS.md`. These numbers describe Pathwise session behavior. They are not construct-valid or criterion-valid, and they do not predict on-the-job performance. This tool is not authorized for employment decisions until a fairness review on real applicants exists. Hiring views must read `traits` and `role_fits`, not `primary_archetype`.

To rebuild the dashboard from an existing log: `python -m analytics.dashboard logs.json`

6. Run Tests and Coverage
Install dev dependencies: `pip install -r requirements-dev.txt`
Run tests: `python -m pytest tests/ -q`
Coverage gate (≥95% line coverage on `pathwise/`, `map_generation/`, `analytics/`, `main.py`): `python -m pytest tests/ --cov=pathwise --cov=map_generation --cov=analytics --cov=main --cov-report=term-missing --cov-config=.coveragerc`
Measured baseline (2026-08-26): **95.0%** with `pathwise/car.py` and spectate/traffic-audit CLI modules omitted in `.coveragerc`.
