# Zippto Night Owl
[Presentation walkthrough and 17 practice answers](docs/walkthrough.md) · [SQL](answers.sql) · [Independent audit](results/audit.csv)

[Deploy on Render](https://render.com/deploy?repo=https://github.com/ratish-1/zip-tto-app)

[Read the CFO memo and evidence](Night-Owl.pdf) · [12 answers and SQL](results/answers.csv) · [Margin bridge](results/economics.csv) · [Experiment](results/experiment.csv)

End the blanket waiver and pilot lower overnight operating costs. Night contribution was −₹21.52 per delivery. The waiver raised order frequency 14.85% while reducing variable night contribution by ₹12.48 per assignment. The randomized evidence covers pricing only.
[Open the live dashboard](https://zippto-night-owl-null.onrender.com) · [Demo walkthrough](docs/guide.md)

![Night Owl overview with weekly orders and contribution by city](docs/overview.png)

## Explore the pilot

Use the sidebar to move between ten views. On mobile, open the arrow at the top left. Try **Simulator** to see how fees, basket size, order volume, refunds and shift costs affect the decision. **Reports** exports a PDF for your selected filters.

![Scenario controls and contribution results](docs/simulator.png)

![Customer segments and repeat buyers](docs/customers.png)

## Ask Zippto

Docker includes [SmolLM2 135M Instruct](https://huggingface.co/HuggingFaceTB/SmolLM2-135M-Instruct) (Apache 2.0) using [Bartowski's Q4_K_M quantization](https://huggingface.co/bartowski/SmolLM2-135M-Instruct-GGUF) and [llama.cpp b5046](https://github.com/ggml-org/llama.cpp/releases/tag/b5046) (MIT). The Linux x86-64 image verifies checksums at build time. No model weights are stored in Git.

Ask a question in Business advisor or Customer support. Python supplies the reference answer. The local language model uses constrained decoding to generate a next step from approved clauses. The constraint prevents invented numbers and unsupported service promises. It cannot answer arbitrary questions. Quick answers skip inference. An optional external provider enables open-ended explanations.

## Architecture

```mermaid
flowchart LR
    A[Orders and cost inputs] --> B[DuckDB model.sql]
    U[Assignments and stores] --> B
    B --> C[Python analysis]
    C --> D[Aggregate Parquet and CSV]
    D --> E[Streamlit on Render]
    E --> F[Interactive views and PDF]
    E --> G[Local answers]
    G --> H1[SmolLM2 suggested next steps]
    E -. Optional opt-in .-> H[OpenAI Responses]
```

## Data model

```mermaid
erDiagram
    STORE ||--o{ DELIVERY : fulfills
    ASSIGNMENT ||--o{ DELIVERY : groups
    DELIVERY ||--o| REFUND : links
    RIDER_RATE ||--o{ DELIVERY : prices
    STORE { string store_id PK }
    ASSIGNMENT { string customer_id PK }
    DELIVERY {
        string order_id PK
        string customer_id FK
        string store_id FK
        int hr FK
    }
    REFUND { string order_id PK }
    RIDER_RATE { int hour PK }
```

The analytical tables are rebuilt offline. The deployed image contains only dashboard code, dependencies and results. It cannot modify customer orders. Read [the methods, limitations and AI disclosure](docs/guide.md).

## Dashboard
Use Python 3.12. Run the following from this directory.

    python -m pip install -r requirements.txt
    python -m streamlit run app.py

Use Streamlit Community Cloud to deploy app.py from the public repository main branch. Choose Python 3.12. The app reads precomputed aggregates and counts of purchase patterns without customer IDs. Keep results/ intact. No raw CSV or key is required. Optional OPENAI_API_KEY belongs in Streamlit secrets only. Public AI use may incur costs, so enable it only with usage controls. The default chat provides filtered local lookups. Run python test_dashboard.py for the UI smoke test.

## Reproduce the analysis

Run model.sql in DuckDB before answers.sql, or use the commands below. The audit independently checks all twelve answers.

Extract the [official v1.1 archive](https://d2ufls9ug2ki79.cloudfront.net/uploaded/1797833337810-zippto_night_owl_v1.1.zip) beside model.sql. Keep this project README. Input zip SHA-256 is 51695f151f550dbf3268389acac242c2fae7973002977125c353b34df342946e.

    python -m pip install -r analysis-requirements.txt
    python check.py
    python run.py
    python verify.py
    python audit.py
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

## Advanced analytics

- **Customers** uses recency, frequency and monetary value (RFM) to group buyers. It also shows next-week returns and a finite-horizon customer value sensitivity calculation. Membership uses all eight pilot weeks. City and test-group filters select the displayed population.
- **Financials** shows growth from the immediately preceding week and cumulative contribution. Expand the city breakdown for the full SQL series.
- **Simulator** compares five plans and tests the impact of lower demand. The default changes of 15% higher volume and 15% lower shift costs are editable assumptions. City recommendations compare the ₹25 pilot fee with each location’s break-even point.
- **Ask Zippto** supports questions such as “Show customer segments”, “Break-even in Mumbai?” and a limited set of Hindi prompts such as “कितने ऑर्डर हुए?” and “रिफंड कैसे मिलेगा?”. Hindi guidance uses deterministic local replies.

Run `python advanced.py` with the raw v1.1 files to regenerate only the new aggregate tables. The full `python run.py` pipeline also runs this step. [advanced.sql](advanced.sql) creates temporary views after [model.sql](model.sql). Only grouped results are exported. See [segment totals](results/segments.csv), [weekly returns](results/weekly_retention.csv), [weekly city trends](results/weekly_trends.csv) and [demo questions](docs/walkthrough.md).
