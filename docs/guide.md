# Demonstration and methods

## Three-minute walkthrough

1. Start with Overview. All four cities lost money at night. Filter to Hyderabad and verify −₹52.14 per delivery. Clear the selection before comparing cities.
2. In Financials, explain how 22% of discounted GMV plus collected fees covers the rider and packaging but leaves too little for night operations. The city heatmap shows each local hour.
3. In Customers, distinguish same-week repeat buying from weekly retention. Profiles contain one code per delivery, using weeks 1–8 for day and 9–16 for night. Repeat counts orders inside the selection. Cohort retention counts a customer at most once each week.
4. In Experiment, point to week eight. Its interval includes zero. Random assignment supports an estimate of fee effects. The launch had no randomized holdout. Shared rider capacity, compositional changes and multiple comparisons limit interpretation.
5. In Simulator, start at observed costs. Increase average collected fees by ₹10, then lower demand. Fee changes do not automatically estimate customer response. One enabled store-night costs ₹2,300 across 16 stores and 56 nights. The refund slider adds a hypothetical share of historical refund cost per order.
6. Open Forecast. Each series compares rolling windows of one to four weeks using mean absolute error on weeks 5–8. Future values hold the winning average constant. Approximate intervals use a random-walk scaling assumption. Coverage has not been validated. Do not treat the range as a guarantee.
7. Ask Zippto “Why Hyderabad?” and switch to Customer support to ask “My order is late”. Use Reports to export a PDF and inspect the SQL behind the answers.

## Validation

The store dimension fixes location spellings. Converting Z timestamps before grouping prevents midnight errors. Refund IDs retain the -R suffix through deduplication and join to the original order. See the PDF for row counts. Run python verify.py with the source files for an independent calculation. Run python test_dashboard.py with only the repository to exercise every page, simulator, filters and support. The checks use the published v1.1 snapshot.

## AI, privacy and operations

AI assisted SQL, interface design, tests and interpretation. The initial generic margin calculation used sales net of refunds as revenue. Reviewing the supplied cost formula corrected this. Counts and nightly contribution were independently checked with pandas. AI outputs require review.

Docker runs SmolLM2 by default with one inference at a time. The model generates short explanations from a grammar of vetted phrases after an unconstrained test produced inaccurate arithmetic. If busy or unavailable, the service keeps the deterministic reference. Direct Python installs use Quick answers by default. For optional generation, configure OPENAI_API_KEY as a private Render environment variable, optionally set OPENAI_MODEL, then select OpenAI in Ask Zippto. Never commit credentials. The backend requests store=false and sends up to six prior messages plus the current question and relevant aggregates. Do not submit personal data. Responses can contain errors. The short session cooldown cannot enforce a spending cap. Configure provider limits and access controls before enabling public paid inference. API failure falls back to local answers.

Support offers general guidance. It has no access to accounts, couriers, refunds or human escalation. Monitoring indicators use historical results and do not send external messages. Free hosting can sleep. A paid always-on deployment and actual support integration would be required for guaranteed service hours.
