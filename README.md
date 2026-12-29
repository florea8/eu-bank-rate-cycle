# EU banks and the rate cycle

[![tests](https://github.com/florea8/eu-bank-rate-cycle/actions/workflows/tests.yml/badge.svg)](https://github.com/florea8/eu-bank-rate-cycle/actions/workflows/tests.yml)

How much did the 2022–2025 ECB rate cycle move net interest income across EU banks, and which banks lose most as rates fall?

**Data:** 82 EU banks reporting in every EBA Transparency Exercise from 2021 to 2025, with quarters from Q4 2020 to Q2 2025. Bank-level data ends at Jun 2025, because the EBA discontinued the Transparency Exercise after the 2025 edition.

## Findings

- **Rate rises lifted net interest income by about a quarter.** Quarterly NII across the 82 banks rose from EUR 70.1bn in Q2 2022, before the first hike, to EUR 88.8bn in Q1 2024 (+27%).
- **Cuts have taken back little so far.** By Q2 2025 the average deposit rate was 1.7 points below its peak, but quarterly NII was only 4% below its high, at EUR 85.2bn.
- **Each point of the rate moves the margin by about 0.13–0.15 pp.** Within banks, a 1-point rise went with a 0.15 pp higher net interest margin (95% CI 0.12–0.18), and a 1-point cut with a 0.13 pp lower one (95% CI 0.09–0.16). Margins give back slightly less than they gained, but the difference is within the error.
- **Banks that kept deposit rates low gained most.** The median bank passed 37% of the rate rise on to its depositors. Banks that passed on less saw their margins rise more (correlation −0.5 between the two).
- **A further 1-point cut would cost these banks about EUR 18bn of NII a year.** Banco Santander (EUR 2.6bn), ING (EUR 1.4bn) and Groupe Crédit Agricole (EUR 1.2bn) lose most in euros, mainly because they are large. A higher share of overnight deposits goes only weakly with a larger loss (correlation 0.27).

Full results: [reports/bank_sensitivity.csv](reports/bank_sensitivity.csv) (one row per bank) and [reports/pooled_sensitivity.txt](reports/pooled_sensitivity.txt).

## Dashboard

A three-page Power BI report. [See it as a PDF](docs/bank-rate-cycle-dashboard.pdf), no Power BI needed.

![Overview: quarterly net interest income of 82 EU banks against the ECB deposit rate](docs/screenshots/overview.png)

**Banks at risk:** which banks lose most from a further 1-point cut, by country, and how deposit pricing relates to margin gains.

![Banks at risk: ranking of banks by estimated yearly loss, and deposit beta against margin gain](docs/screenshots/banks-at-risk.png)

**Bank detail:** one bank's income, margin and deposit cost next to all 82.

![Bank detail: Banco Santander against all 82 banks](docs/screenshots/bank-detail.png)

The report is saved as a Power BI Project, so the data model and its DAX measures can be read in [powerbi/](powerbi/BankRateCycle.SemanticModel/definition/tables) as text. To open it:

1. Run `bankcycle run` (see [Run it](#run-it)) so PostgreSQL has the data.
2. Open `powerbi/BankRateCycle.pbip` in Power BI Desktop.
3. Select **Refresh** and sign in with the **Database** option, using `PGUSER` and `PGPASSWORD` from `.env`. If the database is not `bankcycle` on `localhost`, change the `Server` and `Database` parameters under **Transform data**.

## Method

- Net interest margin (NIM) is annualised quarterly NII over total assets. The ECB rate is the deposit facility rate averaged over each quarter.
- The rate path is split into `rate_up`, the rise up to the peak, and `rate_down`, the fall after it, so rises and cuts each get their own slope.
- Per bank: `nim_pct ~ rate_up + rate_down`. Pooled: the same model with a fixed effect per bank and standard errors clustered by bank.
- The NII cost of a 1-point cut is the bank's cut slope applied to its latest total assets.
- The deposit beta is the slope of the bank's deposit cost (annualised deposit interest expense over deposits) on `rate_up`: the share of the rate rise passed on to depositors.
- Limits: 19 quarters per bank, no control for loan growth, hedging or fees, and the cutting phase is only four quarters long.
- Only 48 of the 82 cut slopes are more than two standard errors from zero, so many single-bank estimates are uncertain. BNP Paribas, fourth in the loss ranking, is not one of the 48.
- 13 of the 82 banks are based outside the euro area (Sweden, Denmark, Poland, Hungary, Romania). For them the ECB rate is only a proxy for the rate they face.

## Run it

Needs Python 3.11+ and PostgreSQL 16, either local or from `docker compose up -d`.

```
cp .env.example .env            # then set PGPASSWORD
python -m venv .venv
.venv/Scripts/pip install -e ".[dev]"
bankcycle run                   # the three steps below in one go
pytest
```

The steps of `bankcycle run`, which can also be run one by one:

- `bankcycle ingest` loads the ECB rates and the EBA files into the raw schema.
- `bankcycle dbt build` builds staging, intermediate and the marts (`dim_bank`, `dim_quarter` and `fct_bank_quarter`), and runs the data tests.
- `bankcycle analyze` estimates the sensitivities and writes them to `reports/` and to `analysis.bank_sensitivity`, which the dashboard reads.

The EBA refuses scripted downloads, so its files are saved by hand into `data/raw/eba/<year>/`. `bankcycle ingest` prints the URL of any missing file and checks each one against its pinned checksum in [config/sources.yaml](config/sources.yaml).

## Stack

Python for ingestion and checks, PostgreSQL and dbt for modelling, statsmodels for the analysis. Power BI for the dashboard.
