# Automated Market Arbitrage & Deal Intelligence Pipeline

A robust, multi-threaded Python ETL pipeline designed to ingest high-volume product feeds, monitor secondary marketplace price drops, evaluate historical sales velocity, and dispatch real-time alerts.

## Core Features
* **Modular ETL Architecture:** Streams and processes large bulk feeds in optimized chunks.
* **Smart Filtering & Scoring:** Formulates statistical market indicators (median sale prices, volatility indices).
* **Multi-Layer Watchdogs:** Automated background workers tracking price deltas, category anomalies, and keyword blacklists.
* **Resilient Network Layer:** Built-in linear backoff retry strategies for external API communication (Telegram, Market APIs) and strict daily request limiters.

## Tech Stack
* **Language:** Python 3.11+
* **Database:** SQLAlchemy ORM / SQLite
* **Logging:** Loguru


## Recommended Setup & Configuration Guide

To get this pipeline operational, please complete the following integration steps across the codebase:

### 1. Target Endpoints & User Lists
* **`download_data_list` Variable:** Ingest your supplier's bulk data by inserting your specific feed target URL into this list.
* **`telegram_user_list` Variable:** Populating this list with at least one valid Telegram Chat ID is mandatory to receive real-time, algorithmic buy-alerts.
* **System Configuration:** Ensure all integer threshold metrics within your operational config file are assigned values tailored to your market's margin requirements.

### 2. Custom Feed Parsing Layer
Because industrial data feeds vary wildly, the ingestion layer is designed to be fully customizable:
* **File Ingestion:** Modify `download_data/csv_download.py` to match the exact network fetching protocol required by your supplier.
* **Data Processing:** Adjust `fetch_data/csv_fetch_data.py` to accurately map, sanitize, and align your target CSV column headers with the database models.

### 3. API Key & Endpoint Requirements
* **Live Marketplace Scanning:** The internal network client located at `apis/official_ebay_api.py` utilizes the official **eBay Browse API** to pull current secondary market catalog listings.
* **Historical Sales Analytics:** The engine located at `analyzer/ebay_market_analyzer.py` relies on the **eBay Average Selling Price API** (hosted on rapidapi.com) to evaluate pricing stability, sales velocity, and historical averages. 
  > *Note: This third-party RapidAPI endpoint is an independent external service utilized as a data source for the analytics engine and is not affiliated with this project.*

### 4. Automation & Execution Logic (via Cronjobs)
For production-ready deployment on a Linux server, the execution scripts are decoupled into two distinct pipelines that feed into the centralized database layer:

* **`main.py` (The Core Pipeline & Ingestion Engine):** This is the master controller. It automates the ingestion of the primary supplier data by fetching, cleaning, and processing the wholesale CSV feed. Once the raw supply data is secured, **it aggregates this with the secondary market data collected by the eBay scanner**, triggers the scoring logic, and dispatches targeted buy-alerts to your Telegram channels.  
* **`ebay_scanner.py` (The Market Demand Crawler):** This script runs independently as a high-frequency background cronjob. Its sole responsibility is to track current secondary market conditions by scanning live listings, capturing active competitor data, and continuously updating your eBay tracking tables (`monitor_products_ebay`, etc.).
---

## Architecture & Closing Note

This system was engineered from the ground up with strict **modularity** in mind. Thanks to the decoupled service-layer architecture, exchanging individual units—such as swapping out data ingestors, upgrading analysis modules, or plugging in a different messaging frontend—can be done seamlessly without breaking core business logic.

### About the Developer
This is my **second major software project**, built within my first year of learning Python development. I focused heavily on implementing clean coding patterns, robust error handling, and scalable database schemas. 

If you have any technical questions, optimization suggestions, or general inquiries, feel free to reach out via email:
📩 **tb.codeworks@gmail.com**



## License & Liability Disclaimer

This project is published without a public open-source license. All rights remain with the author. 

* **Personal Use:** You are free to view, fork, download, and execute this code for personal, educational, and private testing purposes.
* **Commercial Restrictions:** You are strictly prohibited from selling, hosting as a paid service, redistributing, or commercializing this software or any of its architectural components.
* **Liability:** The software is provided "as is", without warranty of any kind. The author is not liable for any financial losses, suspended marketplace or API accounts, or infrastructure damages caused by the execution or modification of this code.