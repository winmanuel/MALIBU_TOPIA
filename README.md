# MALIBU-TOPIA — DGRMS V1.6 | Case study and dashboard orientation
Godwin Emmanuel Bandawa — research prototype.

## Install this update (existing V1.5 installation)
1. Stop Streamlit and back up your existing app.py and README.md.
2. Extract the update ZIP directly into your existing MALIBU_TOPIA folder. Overwrite app.py and README.md; add case_study.py and the assets/ folder next to app.py.
3. Keep your existing data/ (baseline.json and hazard.csv), .streamlit/, model.py, dashboard_tools.py, requirements.txt, setup.bat, run.bat and tests unchanged.
4. Restart run.bat. A new session opens Case Study Description; all previous workspaces remain available in the sidebar.
5. For Streamlit Community Cloud, commit app.py, README.md, case_study.py and the five assets/ PNGs to the existing repository. The app entrypoint remains app.py; no new dependencies are needed.

## V1.6 additions
A report-grounded introductory workspace describes the unavoidable fault crossing, the hypothetical geology and infrastructure analogue, the system boundary, risk pair, PBD chain, stakeholder/engineer feedback workflow and treatment concept. Five original report illustrations are embedded as local PNGs. Direct navigation buttons use the existing workspace state. Original report benchmarks on the introduction are static, distinctly labelled; active estimates remain in the sidebar and existing workspaces. This is a presentation-only extension: no model, hazard data, assumptions, calculations, criteria or treatment implementation changed. The case page is the default for new sessions; existing workspace selection is preserved in an active session.

Assets: fault_tunnel.png (cover/Figure 3), corridor_b_map.png (Figure 1), longitudinal_section.png (Figure 2), system_response.png (Section 4.2.2.2), articulated_lining.png (Figure 17). Source: supplied final report. The Corridor B figures are credited to the Leggett Tunnel Game educational materials; confirm permission before public redistribution if required.

## Authoritative baseline
Source: Godwin Emmanuel Bandawa, final report *Probabilistic Performance-Based Seismic Risk Assessment of Fault–Tunnel Interaction in the Firenze–Bologna Railway: The MALIBU-TOPIA Section*, Tables 6–9, 14–18, 24 and Appendix A (PDF pages 44–50). All 12 independent triangular mechanical distributions remain unchanged, seed 42, 200,000 draws, 170,741 stable, alpha 0.70, beta 0.50, D1, DS0–DS4 active. Exact costs EUR [0,10110.32,100000,422349.06,1688792.45]; days [0,1,5,25,77]. All five original hazard curves and exact annual exceedance rates restored. Return periods derived as reciprocal of rates. Baseline mean 100-year expected losses EUR 7026.280561754926 and 0.3617442023897477 days; treated alpha 0.40 gives EUR 2335.5826665 and 0.1242793343 days. Default criteria EUR 450000 and 36.5 days (365 days/year as in report). The dashboard's economic percentage is a configurable whole-horizon budget, default 10% in 100 years; if changing the horizon, set the percentage to 0.1 times years to match the report's annual 0.1% rule. EUR 4.5M is the provisional local exposed asset value, not verified whole project cost. Zero inflation and discount reproduce the report's undiscounted constant-cost model. Treatment cost remains unpriced (p. 40); no verified construction cost was provided.

## Dashboard extensions (not original report inputs)
D2 starter medians 8,12,18,30,60 mm; compatibility must be confirmed. DS5 is inactive by default; 60 mm, EUR 4.5M, 180 days are illustrative only. Wavelength 15 m is an illustration within D1, not a measured profile. Five sample budgets and adaptive stopping are added tools, default single 200k run. Sensitivity dashboard is exploratory, not a complete reproduction of report Table 21. The conditional stability model excludes initially unstable draws; this is not an assessment of human safety or all railway hazards. Treatment changes response only, not hazard. Economic benefit covers avoided direct repairs; downtime not monetised. Sticky menu and sidebar remain as V1.4; browser behaviour depends on Streamlit version. Configuration changes require form submission; state/history session-based, exportable, no role authentication.

## Tests
From application directory after installation: `.venv\Scripts\python.exe test_model.py` and `.venv\Scripts\python.exe test_update.py`. All five original and treated cases verified against report rounding; mean baseline matches Appendix A assertions at floating-point precision. App syntax checked; live Streamlit browser not tested in packaging environment. Original report PDF is not redistributed in this patch. No external standards or INGV data revalidation was undertaken: this is a report-to-dashboard consistency audit.

## V1.6 verification
Python syntax and original-file diff checked; original PNG files verified. The V1.6 packaging environment did not contain Streamlit or the existing data/ folder, so live browser and numerical regression tests must be run in the existing installation. No numerical files are replaced.
