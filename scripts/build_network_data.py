"""Build network dataset from scraped SET50 and major shareholder data.

Creates:
  - network_edges.csv : company -> shareholder relationships
  - network_nodes.csv : all unique nodes with types and sizes
"""
import logging
from pathlib import Path

import pandas as pd
import networkx as nx

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

DATA_DIR = Path(__file__).resolve().parent.parent / "data"


def load_data() -> tuple[pd.DataFrame, pd.DataFrame]:
    """Load scraped CSV files."""
    companies = pd.read_csv(DATA_DIR / "set50_companies.csv")
    shareholders = pd.read_csv(DATA_DIR / "major_shareholders.csv")
    logger.info(f"Loaded {len(companies)} companies, {len(shareholders)} shareholder records")
    return companies, shareholders


def build_edges(shareholders: pd.DataFrame) -> pd.DataFrame:
    """Build edges DataFrame from company to shareholder."""
    edges = shareholders.copy()
    edges = edges.rename(columns={
        "symbol": "source",
        "shareholder_name": "target",
    })
    edges["relationship"] = "major_shareholder"

    # Weight based on holding_percent
    edges["weight"] = edges["holding_percent"].fillna(1.0)

    edges = edges[[
        "source", "target", "relationship",
        "shareholder_rank", "holding_percent", "weight",
    ]]
    logger.info(f"Built {len(edges)} edges")
    return edges


def build_nodes(
    companies: pd.DataFrame, edges: pd.DataFrame
) -> pd.DataFrame:
    """Build nodes DataFrame with metadata."""
    G = nx.Graph()
    for _, row in edges.iterrows():
        G.add_edge(row["source"], row["target"])

    # Compute node degrees
    degrees = dict(G.degree())

    company_nodes = []
    for _, row in companies.iterrows():
        symbol = row["symbol"]
        company_nodes.append({
            "node_id": symbol,
            "label": f"{symbol} - {row.get('company_name', '')}",
            "node_type": "company",
            "sector": row.get("sector", ""),
            "size": degrees.get(symbol, 1),
        })

    # Shareholder nodes
    shareholder_nodes = []
    shareholder_names = edges["target"].unique()
    for sh_name in shareholder_names:
        # Count how many companies this shareholder is connected to
        connected = edges[edges["target"] == sh_name]
        shareholder_nodes.append({
            "node_id": sh_name,
            "label": sh_name,
            "node_type": "shareholder",
            "sector": "",
            "size": degrees.get(sh_name, 1),
        })

    nodes = pd.DataFrame(company_nodes + shareholder_nodes)
    logger.info(f"Built {len(nodes)} nodes ({len(company_nodes)} companies, {len(shareholder_nodes)} shareholders)")
    return nodes


def main():
    """Main entry point."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    companies, shareholders = load_data()

    edges = build_edges(shareholders)
    edges.to_csv(DATA_DIR / "network_edges.csv", index=False, encoding="utf-8-sig")
    logger.info(f"Saved edges to {DATA_DIR / 'network_edges.csv'}")

    nodes = build_nodes(companies, edges)
    nodes.to_csv(DATA_DIR / "network_nodes.csv", index=False, encoding="utf-8-sig")
    logger.info(f"Saved nodes to {DATA_DIR / 'network_nodes.csv'}")

    # Compute network metrics
    G = nx.from_pandas_edgelist(edges, "source", "target")
    logger.info(f"Network has {G.number_of_nodes()} nodes, {G.number_of_edges()} edges")
    logger.info(f"Network density: {nx.density(G):.6f}")


if __name__ == "__main__":
    main()
