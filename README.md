# Bright Data Integration - High-Performance Web Scraper

> A production-ready, asynchronous web scraping system designed for large-scale data discovery and historical snapshot archiving.
> Architecture proudly crafted by Nia 喵.

## 🚀 Key Features

1.  **Fully Asynchronous Architecture**: Built with `asyncio` and `aiohttp`, capable of handling tens of thousands of concurrent requests with minimal memory footprint.
2.  **Anti-Bot Detection**: Seamless integration with Bright Data (Luminati) Super Proxy and `fake-useragent` for request header randomization.
3.  **Immutable Snapshot Strategy**: Implements an "Append-Only" historical snapshot pattern in the database, perfect for recurring weekly/monthly data runs.
4.  **Resilient Design**: Includes exponential backoff retries, graceful shutdown, and safe connection pool management.
5.  **Smart Proxy Fallback**: Automatically detects missing proxy credentials and falls back to local direct connection for testing purposes.

## 🛠️ Project Structure

*   `config/config.yaml`: Global configuration for DB, Bright Data, and scraper limits.
*   `db/schema.sql`: Database initialization script optimized for MySQL 8.0 with efficient indexing.
*   `src/common/`: Core infrastructure including Logger, DB Pool, and Proxy Manager.
*   `src/script_a_discovery.py`: Profile Discovery Script (Script A). Scans ID ranges to identify active profile URLs.
*   `src/script_b_scraper.py`: Historical Data Scraper (Script B). Extracts numeric stats and saves them as snapshots.
*   `src/db_init.py`: One-click remote database initialization and permission granting tool.

## 💻 Setup & Usage

### 1. Environment Setup
Requires **Python 3.8+**.

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Initialize MySQL Database (using root credentials)
python src/db_init.py
```

### 2. Configuration
Edit `config/config.yaml` to provide your:
*   MySQL host, user, and password.
*   Bright Data Proxy Zone credentials.

### 3. Execution
```bash
# Run Script A: Discover active profiles
python src/script_a_discovery.py

# Run Script B: Collect data and save historical snapshots
python src/script_b_scraper.py
```

## 📐 Architecture & Anti-bot Tactics

1.  **Concurrency Control (Semaphore)**: Strictly limits the rate of simultaneous requests to protect local resources and avoid target server bans.
2.  **Jittered Backoff**: Random delays between retries to avoid triggering WAF patterns.
3.  **Connection Reuse**: Utilizes `aiohttp.TCPConnector` to maintain a pool of persistent connections, reducing TLS handshake latency.
4.  **Data Integrity**: Every run is assigned a unique `run_id`, ensuring historical data is never overwritten and remains traceable.
