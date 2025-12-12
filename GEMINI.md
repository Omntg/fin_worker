# Gemini Project Context

## Overview
This project is an automated financial data pipeline designed to fetch historical stock market data (BIST) from TradingView, perform technical analysis, and archive both raw and processed data into a Supabase database. The system is designed to run automatically via GitHub Actions on a daily schedule.

## Core Objectives
1.  **Data Ingestion:** Fetch 4-hour and Daily OHLCV (Open, High, Low, Close, Volume) data for specified assets using `tvDatafeed`.
2.  **Technical Analysis (TA):** Calculate user-defined technical indicators (e.g., RSI, MACD, Moving Averages) on the fetched data.
3.  **Data Persistence:** Securely upload both raw market data and calculated technical signals to a Supabase (PostgreSQL) database using "upsert" logic to prevent duplicates.
4.  **Automation:** Orchestrate the entire workflow using GitHub Actions (CI/CD) to run periodically (CRON) without human intervention.

## Project Roadmap

### Phase 1: Database & Environment Setup
- [ ] Define Supabase table schemas for `market_data` and `technical_signals`.
- [ ] Configure `secrets.json` and environment variables for local and cloud execution.
- [ ] Implement `database_manager.py` to handle Supabase connections and data insertion.

### Phase 2: Technical Analysis Implementation
- [ ] Integrate a TA library (e.g., `pandas-ta`).
- [ ] Define the specific list of indicators to calculate.
- [ ] Create an analysis module that takes raw DataFrames and appends indicator columns.

### Phase 3: Pipeline Integration
- [ ] Refactor `tw_data_4s.py` (or create `main_pipeline.py`) to chain the steps:
    1.  `Fetch Data` ->
    2.  `Calculate TA` ->
    3.  `Push to Supabase`
- [ ] Ensure error handling (e.g., if TV fails, don't crash, log the error).

### Phase 4: GitHub Actions Deployment
- [ ] Create `.github/workflows/daily_analysis.yml`.
- [ ] Set up GitHub Secrets (SUPABASE_URL, SUPABASE_KEY, TV_SESSION_ID).
- [ ] Test the workflow on a schedule.

## Workflow & Usage

### 1. Authentication (One-time / Maintenance)
Run the login script to update `secrets.json` if the session expires.
```bash
python login_tv.py
```

### 2. Manual Execution (Testing)
Run the main pipeline locally to test fetching, analysis, and DB upload.
```bash
python tw_data_4s.py
```

## Key Files
*   `tw_data_4s.py`: currently the main entry point (to be refactored).
*   `login_tv.py`: Selenium-based authentication script.
*   `secrets.json`: (Gitignored) Local secrets storage.
*   `1g_data.csv` / `4s_data.csv`: Intermediate storage files.

## Dependencies
*   Python 3.12+
*   `tvDatafeed`
*   `pandas`
*   `pandas-ta` (To be added)
*   `supabase` (To be added)
*   `selenium`
*   `webdriver_manager`