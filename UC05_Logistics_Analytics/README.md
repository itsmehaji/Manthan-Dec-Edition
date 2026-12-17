# UC05 | Shipment Delivery & Charge Reconciliation

A student-friendly Python/Pandas analytics pipeline and four-screen Streamlit BI dashboard for a simulated logistics assessment. The dashboard reads the exact analytical snapshot produced by the refined student notebook's business rules. It does not estimate rates again when a user changes filters.

## Business questions

1. How many received rows represent unique logical shipments?
2. Which eligible delivered shipments missed their promised time?
3. Which eligible open shipments are overdue at the inferred cutoff?
4. Which INR charges differ from an empirical benchmark and need investigation?

**Important limitation:** `UC05_Logistics_Reference.json` is unavailable. Cutoff is the maximum parseable dispatch/delivery event (not promised date); timestamps without explicit timezone are assumed UTC. Contract IDs/carrier mappings are inferred from observed patterns. No official SLA target or rate card is available. No FX conversion is attempted. Statistical differences are not verified overbilling, savings or recoverable amounts. All data is simulated. The dashboard is a snapshot, not a real-time tracking system.

## 1. Run locally (Windows / VS Code)

Unzip the project and open the extracted `UC05_Logistics_Analytics` folder in VS Code. You can run the dashboard immediately using the bundled processed files; the raw CSV is not required for viewing.

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

If PowerShell prevents activation, run `.\.venv\Scripts\python.exe -m pip install -r requirements.txt` and `.\.venv\Scripts\python.exe -m streamlit run app.py` directly. Python 3.13 is the pipeline's tested version; use a supported Python 3.13 installation. Open the local URL printed by Streamlit (typically `http://localhost:8501`).

## 2. Rebuild the analytical snapshot

Copy your original `UC05_Logistics_Unclean_200k.csv` into `data/raw/`. Run from the repository root:

```powershell
python -m src.reconcile
python -m unittest discover -s tests -v
```

Alternatively, pass `--source` with the CSV path. The pipeline validates and regenerates the dashboard files. Full reconciled and quarantine CSVs with raw notes are written to **local-only** `data/audit/`; the public-facing data under `data/processed/` excludes `delivery_note`. Do not commit the raw file or local audit exports. Source rows are CSV record positions, including the header, not physical line numbers for multiline CSVs.

The source-specific LC/LR and numeric ID assumptions intentionally fail on unfamiliar conflicting record structures. This is a UC05 prototype, not a general-purpose logistics ingestion system. Do not overwrite reference assumptions automatically when a new reference file arrives; review and version the rules first.

For the learning notebook: install `jupyter ipykernel` in the same environment. Copy the raw CSV beside the notebook inside `notebooks/`, open it and use Restart Kernel and Run All. Its original exports go to `notebooks/data/student_processed/`; the script is the publishing path for the dashboard. Both use the same frozen analytical method, verified on the supplied CSV. Future business-rule changes must be synchronized and tested against both.

## 3. Understand the code before presenting

- `src/reconcile.py`: reads raw data, removes exact repeats, separates verified LC versions, cleans fields, assigns mutually exclusive populations, fits the existing held-out NumPy benchmark, builds the issue queue and exports files. This is the analytical layer.
- `src/views.py`: short reusable Pandas functions for filters, rates, counts and snapshot consistency. Empty selection means all values; different filters combine with AND.
- `app.py`: visual presentation, widgets, charts and downloads. It never reclassifies rows or refits the empirical rates.
- `tests/test_reconciliation.py`: seven tests of the provided snapshot, including the 32 notebook baseline metrics, filters, empty selections, literal ID search, billing separation and row lineage.

## 4. Dashboard workflow

| Screen | Contents |
| --- | --- |
| Executive Overview | Global KPIs, nested reconciliation funnel, exclusive waterfall, quality flags, summary and quarantine downloads |
| Delivered Performance | Carrier/service/route filters, on-time and late counts, comparison rankings, late-delay boxplot, paginated records and download |
| Open Overdue Tracker | Carrier/route filters, overdue rate, age buckets, aging filter for record table, oldest first and download |
| Billing & Investigation | Ordinary comparable INR and separate outlier KPIs, coverage, charge charts, fixed-threshold sensitivity, priority/issue/ID search and downloads |

The executive screen is global. Use the numbered sidebar navigation or the overview action shortcuts; only the selected screen is rendered. Shipment filters are independent and persist when navigating away and back. Reset clears the page shipment filters. Billing has two focused workspaces (Charge analysis and Investigation queue); billing shipment filters apply to both. Displayed counts are based on all matching rows, not the 100-row page. The aging bucket selector affects the tracker table only. Record previews show up to 100 rows; all matching records and original column names are included in CSV exports. Supporting evidence, methodology and downloads are grouped in expanders. Queues contain multiple issue entries per shipment. Rank score is meaningful only within a given issue type.

## 5. Acceptance checks (supplied dataset)

| Metric | Expected |
| --- | ---: |
| Received rows | 200,000 |
| Exact repeats | 8,000 |
| LC versions | 2,000 |
| Unique LR | 190,000 |
| Eligible delivered | 141,112 |
| On-time delivered | 87,675 |
| Late delivered | 53,437 |
| Eligible open / overdue | 18,241 / 18,241 |
| Ordinary comparable INR | 136,215 |
| Separate outliers | 7,886 |
| Ordinary actual INR | 41,629,129.43 |
| Ordinary expected INR | 41,667,517.41 |
| Ordinary signed difference INR | -38,387.98 |
| Investigation entries / distinct shipments | 109,853 / 97,534 |

All 32 previously recorded metrics match (money checked to half a paisa). The new fixed-threshold sensitivity table holds model predictions constant; it does not change baseline eligibility. The separate ambiguous-date count refines the slash-format definition; the existing issue flag remains unchanged.

## 6. GitHub and Streamlit Community Cloud

First run the local app and complete the redesigned UI checklist in `reports/validation.md`. Review the simulated data and your assessment's publication permissions before committing any row-level information. Use a private repository if necessary. Raw files and full audit CSVs are ignored by Git. No secrets or API keys are required. The compressed dashboard files are included to avoid runtime processing and large uncompressed Git files.

Create an empty GitHub repository. In the project root:

```bash
git init
git add .
git status
git commit -m "Build UC05 logistics analytics dashboard"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/YOUR_REPOSITORY.git
git push -u origin main
```

On [Streamlit Community Cloud](https://share.streamlit.io/), connect GitHub, create an app using an existing repository, select the repository and `main` branch, and set the entrypoint to `app.py`. In Advanced settings select Python 3.13 if available. Deploy and inspect the logs. Dependency declaration is in the root `requirements.txt`. The official guide is [Deploy your app on Community Cloud](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy).

**Verification boundary:** the Python pipeline and automated tests ran successfully on Python 3.13.5. Streamlit is not installed in the authoring environment and its package could not be retrieved there. The redesigned interactive app has been syntax-checked and its screen bodies exercised with a non-Streamlit test double, not run in a real Streamlit server. The seven analytical tests were rerun unchanged. Local UI smoke testing and live deployment remain required. No repository was pushed and no cloud app was created.

## 7. UI redesign notes

Version 2 changes only the presentation layer (`app.py`, `.streamlit/config.toml`) and documentation. `src/reconcile.py`, `src/views.py`, the notebook, baseline and all processed datasets are unchanged. The interface uses native Streamlit controls plus a small static stylesheet; no JavaScript, new dependencies, or external services. Use the sidebar for navigation, overview shortcuts to start an investigation, and the Previous/Next actions for a guided walkthrough. All previous filters, comparisons, downloads and limitations remain available.

## 8. Responsible use

`delivery_note` is never evaluated, executed or sent to an LLM. The two known markers are flagged as passive data, not a complete security detector. The local notebook contains the marker strings in code for matching. Dashboard-facing CSVs exclude the notes. Human review is required to verify current shipment status, official reporting cutoff, tariffs and any operational cause. AI-assisted development and narrative used no external API calls; assumed incremental API charge ₹0 (subscription and computing excluded). Human sign-off pending.
