# Zippto Night Owl
[Deploy on Render](https://render.com/deploy?repo=https://github.com/ratish-1/zip-tto-app)

[Read the CFO memo and evidence](Night-Owl.pdf) · [12 answers and SQL](results/answers.csv) · [Margin bridge](results/economics.csv) · [Experiment](results/experiment.csv)

End the blanket waiver and pilot lower overnight operating costs. Night contribution was −₹21.52 per delivery. The waiver raised order frequency 14.85% while reducing variable night contribution by ₹12.48 per assignment. The randomized evidence covers pricing only.

## Dashboard
Use Python 3.12. Run the following from this directory.

    python -m pip install -r requirements.txt
    python -m streamlit run app.py

Use Streamlit Community Cloud to deploy app.py from the public repository main branch. Choose Python 3.12. The app reads precomputed aggregates and counts of purchase patterns without customer IDs. Keep results/ intact. No raw CSV or key is required. Optional OPENAI_API_KEY belongs in Streamlit secrets only. Public AI use may incur costs, so enable it only with usage controls. The default chat provides filtered local lookups. Run python test_dashboard.py for the UI smoke test.

## Reproduce the analysis
Extract the [official v1.1 archive](https://d2ufls9ug2ki79.cloudfront.net/uploaded/1797833337810-zippto_night_owl_v1.1.zip) beside model.sql. Keep this project README. Input zip SHA-256 is 51695f151f550dbf3268389acac242c2fae7973002977125c353b34df342946e.

    python -m pip install -r analysis-requirements.txt
    python check.py
    python run.py
    python verify.py
    python report.py

check.py loads model.sql into DuckDB. run.py rebuilds the answer table, profiles, city economics, experiment and forecast. verify.py cross-checks with pandas. The report narrative is written specifically for v1.1. The SQL uses cost_sheet.json constants. Night means [00,04) IST. Week 1 starts 28 September 2026. Conversion is at least one delivered night order. Delta is waiver minus control. See page 4 for uncertainty and page 5 for AI disclosure.

## Walkthrough
- Why use order IDs? UTC and local copies can represent one transaction. Exact matching leaves 2,569 extra records.
- Why negative margin? ₹113.71 revenue less ₹58 rider, ₹7 packaging and ₹70.23 store cost. Empty enabled nights remain chargeable.
- Could the result be wrong? Shared capacity may cause interference. A repeat purchase during a promotion cannot establish durable habit. A randomized availability test and post-promotion follow-up would address different questions.

## Docker and Render
Build with `docker build -t zippto-night-owl .` and run `docker run --rm -p 8501:8501 zippto-night-owl`. Browse to http://localhost:8501. To supply an organizational CA during build, add `--secret id=ca,src=/path/to/ca-bundle.crt` to the build command.

On Render select New > Blueprint, connect the repository and apply render.yaml. The service listens on Render's PORT. Check /_stcore/health and open the dashboard after deployment. Free instances can sleep between visits. The dashboard reads a fixed eight-week snapshot.

## Original project description

ZipTTo is a modern application designed to deliver a fast, secure, and user-friendly digital experience. This repository contains the application source code, configuration, assets, and documentation.
