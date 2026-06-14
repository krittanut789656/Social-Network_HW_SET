# SET50 Major Shareholder Network

An interactive social network visualization of ownership relationships between SET50 listed companies and their top 5 major shareholders, using data from the Stock Exchange of Thailand (SET).

## Objective

Map the ownership structure of Thailand's 50 largest publicly traded companies (SET50 index) by:

1. Scraping all SET50 stock symbols from the SET website.
2. Retrieving the top 5 major shareholders for each company.
3. Building a bipartite network graph connecting companies to their shareholders.
4. Visualizing the network interactively with a Streamlit web application.

## Data Sources

- **SET50 Company List:** [SET50 Overview](https://www.set.or.th/th/market/index/set50/overview)
- **Major Shareholders:** SET stock quote pages (e.g., [ADVANC Example](https://www.set.or.th/th/market/product/stock/quote/ADVANC/major-shareholders))

Data is accessed via the SET public JSON API with a browser session to bypass Cloudflare anti-bot protection.

## Methodology

1. **Scraping:** Uses Playwright to obtain a Cloudflare-authenticated browser session, then calls the SET JSON API with the session cookies.
2. **SET50 Composition:** `GET /api/set/index/set50/composition?lang=th` returns all 50 constituent stocks.
3. **Major Shareholders:** `GET /api/set/stock/{SYMBOL}/shareholder?lang=th` returns top shareholders for each symbol.
4. **Network Construction:** A bipartite network where:
   - Company nodes connect to their shareholder nodes.
   - Edge weight is based on holding percentage.
   - Node size reflects the number of connections (degree).

## Project Structure

```
Social-Network_HW_SET/
├── app.py                    # Streamlit application
├── requirements.txt          # Python dependencies
├── README.md                 # This file
├── data/
│   ├── set50_companies.csv   # SET50 company information
│   ├── major_shareholders.csv # Top 5 shareholders per company
│   ├── network_edges.csv     # Company-shareholder relationships
│   └── network_nodes.csv     # All nodes with metadata
├── scripts/
│   ├── scrape_set50.py       # Scrapes SET50 company list
│   ├── scrape_major_shareholders.py  # Scrapes major shareholders
│   └── build_network_data.py # Builds network CSV files
└── .gitignore
```

## How to Run Locally

### Prerequisites

- Python 3.10+
- pip

### Setup

```bash
# Clone the repository
git clone https://github.com/krittanut789656/Social-Network_HW_SET.git
cd Social-Network_HW_SET

# Install dependencies
pip install -r requirements.txt

# Install Playwright browser
playwright install chromium

# Run the scraping scripts (optional - pre-scraped data is included)
python scripts/scrape_set50.py
python scripts/scrape_major_shareholders.py
python scripts/build_network_data.py

# Launch the Streamlit app
streamlit run app.py
```

The app will open at `http://localhost:8501`.

## How to Deploy on Streamlit Community Cloud

1. Push this repository to GitHub:
   ```bash
   git remote add origin https://github.com/krittanut789656/Social-Network_HW_SET.git
   git push -u origin main
   ```

2. Go to [Streamlit Community Cloud](https://streamlit.io/cloud).
3. Sign in with your GitHub account.
4. Click **"New app"** and select this repository.
5. Set:
   - **Repository:** `krittanut789656/Social-Network_HW_SET`
   - **Branch:** `main`
   - **Main file:** `app.py`
6. Click **"Deploy"**.

The app will use the pre-scraped CSV files in the `data/` directory, so no scraping is needed at runtime.

## Features

- Interactive network graph with drag, zoom, and hover tooltips
- Sidebar filters: company symbol, sector, shareholder name, minimum holding %
- Summary metrics: number of companies, shareholders, edges, network density
- Data tables: company list, shareholder details, edge list, degree analysis
- Interpretation section with key insights about ownership concentration

## Limitations

- Only the **top 5** shareholders per company are included, which may undercount smaller holders.
- Shareholder names may appear in different variations (Thai/English) across companies.
- Data is as of the latest filing date for each company, which may vary.
- The scraping approach depends on the continued availability of the SET public API.
- Some API endpoints require Cloudflare cookies, which expire; re-run the scraping scripts if data becomes stale.

## Disclaimer

This project is for **educational and research purposes only**. The data is sourced from publicly available information on the Stock Exchange of Thailand website. No investment advice is provided. Users should verify all data independently before making any decisions.

The scraping scripts include respectful delays between API requests and adhere to standard rate-limiting practices. Please review and comply with the SET website terms of use.

## License

MIT
