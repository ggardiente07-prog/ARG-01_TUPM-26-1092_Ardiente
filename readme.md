# Engineering Data Analytics Web Application

**Topic ID: AGR-01 — Sensor-Based Smart Farming & Evapotranspiration ($\text{ET}_0$) Analytics**

**Status:** Approved dataset and Activity 10 application foundation integrated.

This project continues the Computer Programming 1 Laboratory Activity 10 Flask application. The Activity 10 application supplied for continuation was reviewed and its authentication, forms, shared navigation, protected-page pattern, and university branding were carried into the research application.

## Current scope

- Flask home, sign-up, sign-in, protected dashboard, dataset preview, methodology, and sign-out pages.
- Activity 10's shared navigation and Technological University of the Philippines Manila logo are included in the research layout. Its protected student-list pattern is adapted as the protected research dashboard and cleaned-data explorer.
- SQLite-backed accounts, password hashing, Flask-Login route protection, Flask-WTF validation, and CSRF tokens.
- Topic-specific research framing for **AGR-01** (Smart Agriculture — Evapotranspiration Rates and Crop Water-Balance Context).
- Reusable analysis functions in `analysis/pipeline.py` for loading, schema validation, numeric/date standardization, cohort filtering, deduplication, physical-bound cleaning, sample statistics (`ddof=1`), `1.5×IQR` outlier flags, Pearson correlations, and seasonal group summaries.
- Config-driven generation of static PNG charts and playable animations in `analysis/visualizer.py`, based on the same cleaned, filtered dataset and served through protected Flask routes.
- Source dataset files are placed under `data/` (`data/raw_agro_weather.csv`) and parsed/cleaned by `analysis/pipeline.py` into `data/cleaned_agr01.csv`.
- `requirements.txt` pins the dependency versions installed for the project; the analysis pipeline has been run locally to generate the listed outputs.
- Current results are from the approved `AGRI_STATION_04` cohort (`2022-01-01` to `2024-12-31`), containing `2,195` raw rows overall across stations, `1,099` candidate rows for `AGRI_STATION_04` before cleaning, and `1,096` clean records (`544` Dry Season and `552` Wet Season rows).
- Observed correlations and seasonal differences inform irrigation and crop water-balance context and should be interpreted as microclimatic indicators rather than direct proof of crop-yield causation.

## Setup

Use Python 3.10 or later. In PowerShell, open this project folder, then run:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:FLASK_SECRET_KEY = (& .\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_hex(32))")
.\.venv\Scripts\python.exe -m flask --app app init-db
.\.venv\Scripts\python.exe -m flask --app app run
```

Keep the last command running while you use the local site. The secret is created for this PowerShell window; create it again in a new window before starting the app there. Do not post or commit the secret. Do not commit `.env`, database files, private account data, or virtual environments. Registration creates the evaluator's account; no account records are included.

## Dataset and approved analysis

The dataset schema uses daily agrometeorological fields (`date`, `station_id`, `et0_mm`, `temp_max_c`, `temp_min_c`, `rel_humidity_pct`, `solar_rad_mj`, `wind_speed_ms`) aligned with official climate and water-balance modeling sources such as NASA POWER (`https://power.larc.nasa.gov/`) and FAO WaPOR / FAO-56 evapotranspiration guidelines (`https://www.fao.org/in-action/remote-sensing-for-water-productivity/`). When adapting external CSV exports or sensor logs, ensure required columns and physical units (`mm/day`, `°C`, `%`, `MJ/m²/day`, `m/s`) are standardized before running the pipeline.

The research focus centers on reference evapotranspiration ($\text{ET}_0$, in `mm/day`) and its relationship with microclimatic drivers (solar radiation, relative humidity, and air temperature) across seasonal regimes (**Dry Season**: November–April; **Wet Season**: May–October). The approved cohort filter isolates `station_id == "AGRI_STATION_04"` over `2022-01-01` through `2024-12-31`, removes duplicate `(date, station_id)` rows and missing or physically invalid records (such as relative humidity outside `[0, 100]%` or negative values), and flags $\text{ET}_0$ outliers via the `1.5×IQR` rule while retaining valid extreme observations in the cleaned dataset.

Run the app, register, sign in, then trigger the analysis action on the protected dashboard to regenerate the results. The pipeline writes `data/cleaned_agr01.csv`, `results.json`, three PNG graphs, two self-contained playable HTML animations, and CSV/JSON summary tables under `outputs/`. Document any dataset provenance, synthetic/derived fields, and methodological limitations transparently in the accompanying IEEE manuscript.

## Activity 10 integration notes

- `app.py` retains the Flask route-based application structure and Flask-Login account flow, then adds protected research routes (`/dashboard`, `/dataset`, `/methodology`) and the analysis action.
- `models.py` retains the persistent user-account model with hashed passwords. The Activity 10 student-list pattern is repurposed for dataset and analysis views; student names and emails are not added to the research database.
- `forms.py` retains validated Flask-WTF account forms, with email validation, password confirmation, stronger password length, and CSRF protection.
- The Activity 10 shared layout and TUP Manila logo are carried into `templates/base.html` and `static/images/TUP.png`. The research dashboard, methodology, data preview, and animated authentication/sign-out views use this shared layout.
- The original Activity 10 database is not copied into this project. Initialize a fresh empty account database with the setup steps above; do not carry over account records.

## Remaining completion work

1. Finalize and verify `requirements.txt` and `.gitignore` in the repository root.
2. Run end-to-end verification of authentication, the 8-stage pipeline, cleaned CSV/audit output, and all generated plots/animations.
3. Complete the aligned 6–8 page IEEE paper with the final results, seasonal/correlation interpretation, evidence boundaries, screenshots, and references.

No Git commit has been made.