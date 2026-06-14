"""SET50 Major Shareholder Network - Streamlit Application.

This app visualizes the relationship between SET50 listed companies
and their top 5 major shareholders as an interactive network graph.
"""
import os
from pathlib import Path

import networkx as nx
import pandas as pd
import plotly.express as px
import streamlit as st
from pyvis.network import Network

st.set_page_config(
    page_title="SET50 Shareholder Network",
    page_icon="",
    layout="wide",
    initial_sidebar_state="expanded",
)

DATA_DIR = Path(__file__).resolve().parent / "data"


@st.cache_data
def load_data():
    """Load all CSV datasets with caching."""
    companies = pd.read_csv(DATA_DIR / "set50_companies.csv")
    shareholders = pd.read_csv(DATA_DIR / "major_shareholders.csv")
    edges = pd.read_csv(DATA_DIR / "network_edges.csv")
    nodes = pd.read_csv(DATA_DIR / "network_nodes.csv")
    return companies, shareholders, edges, nodes


@st.cache_data
def compute_network_metrics(edges_df):
    """Compute network metrics from edges."""
    G = nx.from_pandas_edgelist(edges_df, "source", "target")
    metrics = {
        "num_companies": len(set(edges_df["source"])),
        "num_shareholders": len(set(edges_df["target"])),
        "num_edges": len(edges_df),
        "density": nx.density(G),
    }
    return metrics, G


def filter_data(companies, shareholders, edges, nodes):
    """Apply sidebar filters to the data."""
    sectors = sorted(companies["sector"].dropna().unique().tolist())
    stock_symbols = sorted(companies["symbol"].unique().tolist())
    shareholder_names = sorted(edges["target"].unique().tolist())

    st.sidebar.header("Filters")

    selected_sectors = st.sidebar.multiselect(
        "Sector", sectors, default=sectors,
        help="Filter by business sector",
    )

    selected_stocks = st.sidebar.multiselect(
        "Company Symbol", stock_symbols, default=[],
        help="Filter by specific company symbols",
    )

    selected_shareholders = st.sidebar.multiselect(
        "Shareholder", shareholder_names, default=[],
        help="Filter by specific shareholder names",
    )

    min_holding = st.sidebar.slider(
        "Minimum Holding %", 0.0, 100.0, 0.0, 0.5,
        help="Minimum shareholding percentage",
    )

    # Apply filters
    filtered_companies = companies.copy()
    if selected_sectors:
        filtered_companies = filtered_companies[
            filtered_companies["sector"].isin(selected_sectors)
        ]

    filtered_symbols = (
        selected_stocks if selected_stocks
        else filtered_companies["symbol"].unique().tolist()
    )

    filtered_edges = edges[
        edges["source"].isin(filtered_symbols)
        & (edges["holding_percent"].fillna(0) >= min_holding)
    ]

    if selected_shareholders:
        filtered_edges = filtered_edges[
            filtered_edges["target"].isin(selected_shareholders)
        ]

    filtered_nodes = nodes[
        (nodes["node_id"].isin(filtered_edges["source"]))
        | (nodes["node_id"].isin(filtered_edges["target"]))
    ]

    filtered_companies = filtered_companies[
        filtered_companies["symbol"].isin(filtered_edges["source"])
    ]

    return filtered_companies, filtered_edges, filtered_nodes


def build_pyvis_network(edges_df, nodes_df):
    """Build a PyVis interactive network graph."""
    net = Network(height="600px", width="100%", bgcolor="#ffffff", font_color="#333333")

    # Add nodes
    for _, row in nodes_df.iterrows():
        node_type = row.get("node_type", "")
        size = row.get("size", 5)

        if node_type == "company":
            color = "#1f77b4"
            title = (
                f"<b>{row['label']}</b><br>"
                f"Type: Company<br>"
                f"Sector: {row.get('sector', 'N/A')}<br>"
                f"Connections: {int(size)}"
            )
        else:
            color = "#ff7f0e"
            title = (
                f"<b>{row['label']}</b><br>"
                f"Type: Shareholder<br>"
                f"Connected Companies: {int(size)}"
            )

        net.add_node(
            row["node_id"],
            label=row["label"],
            title=title,
            color=color,
            size=min(size * 5 + 10, 50),
        )

    # Add edges
    for _, row in edges_df.iterrows():
        weight = row.get("weight", 1)
        holding = row.get("holding_percent", None)
        holding_str = f"{holding:.2f}%" if pd.notna(holding) else "N/A"
        title = (
            f"Relationship: Major Shareholder<br>"
            f"Rank: #{int(row['shareholder_rank'])}<br>"
            f"Holding: {holding_str}"
        )
        net.add_edge(
            row["source"],
            row["target"],
            title=title,
            value=weight,
            width=max(weight / 5, 0.5) if pd.notna(weight) else 1,
        )

    net.set_options("""
    {
      "physics": {
        "enabled": true,
        "stabilization": {"iterations": 100},
        "solver": "forceAtlas2Based",
        "forceAtlas2Based": {
          "gravitationalConstant": -50,
          "centralGravity": 0.005,
          "springLength": 200,
          "springConstant": 0.02,
          "damping": 0.4
        }
      },
      "interaction": {
        "hover": true,
        "tooltipDelay": 200,
        "zoomView": true,
        "dragView": true
      },
      "edges": {
        "smooth": {"type": "continuous"},
        "color": {"color": "#aaaaaa", "highlight": "#555555"}
      }
    }
    """)

    return net


def main():
    # Title
    st.title("SET50 Major Shareholder Network")
    st.markdown(
        "Interactive visualization of ownership relationships between "
        "SET50 listed companies and their top 5 major shareholders."
    )

    # Load data
    with st.spinner("Loading data..."):
        companies, shareholders, edges, nodes = load_data()

    # Sidebar filters
    filtered_companies, filtered_edges, filtered_nodes = filter_data(
        companies, shareholders, edges, nodes
    )

    # Compute metrics
    metrics, G_full = compute_network_metrics(filtered_edges)

    # ============ TOP METRICS ============
    col1, col2, col3, col4, col5 = st.columns(5)
    with col1:
        st.metric("Companies", metrics["num_companies"])
    with col2:
        st.metric("Shareholders", metrics["num_shareholders"])
    with col3:
        st.metric("Edges", metrics["num_edges"])
    with col4:
        st.metric("Density", f"{metrics['density']:.4f}")
    with col5:
        # Top connected shareholder
        if filtered_edges.empty:
            st.metric("Top Shareholder", "N/A")
        else:
            top_sh = (
                filtered_edges.groupby("target")
                .size()
                .sort_values(ascending=False)
                .head(1)
            )
            top_name = top_sh.index[0][:12] + ".." if len(top_sh.index[0]) > 12 else top_sh.index[0]
            st.metric("Top Shareholder", top_name, f"{top_sh.iloc[0]} links")

    # ============ NETWORK GRAPH ============
    st.subheader("Network Visualization")
    st.info(
        " Nodes: Blue = Company, Orange = Shareholder. "
        "Hover over nodes and edges for details. Drag to rearrange. Scroll to zoom."
    )

    if filtered_edges.empty:
        st.warning("No data matches the current filters. Adjust your filter criteria.")
    else:
        net = build_pyvis_network(filtered_edges, filtered_nodes)
        net_html = net.generate_html()
        st.components.v1.html(net_html, height=620, scrolling=False)

    # ============ DATA EXPLORATION ============
    st.subheader("Data Tables")

    tab1, tab2, tab3, tab4 = st.tabs([
        "SET50 Companies", "Major Shareholders", "Edge List", "Network Metrics",
    ])

    with tab1:
        st.dataframe(
            filtered_companies[
                ["symbol", "company_name", "sector", "industry"]
            ].sort_values("symbol"),
            use_container_width=True,
            hide_index=True,
        )

    with tab2:
        sh_display = shareholders[
            shareholders["symbol"].isin(filtered_edges["source"])
        ]
        st.dataframe(
            sh_display[
                ["symbol", "shareholder_rank", "shareholder_name",
                 "shares", "holding_percent"]
            ].sort_values(["symbol", "shareholder_rank"]),
            use_container_width=True,
            hide_index=True,
        )

    with tab3:
        st.dataframe(
            filtered_edges[
                ["source", "target", "shareholder_rank",
                 "holding_percent", "weight"]
            ].sort_values(["source", "shareholder_rank"]),
            use_container_width=True,
            hide_index=True,
        )

    with tab4:
        # Degree centrality
        if not filtered_edges.empty:
            G = nx.from_pandas_edgelist(filtered_edges, "source", "target")

            degree_df = pd.DataFrame([
                {"Node": node, "Degree": deg}
                for node, deg in G.degree()
            ]).sort_values("Degree", ascending=False)

            degree_df["Type"] = degree_df["Node"].apply(
                lambda n: (
                    "Shareholder" if n in set(filtered_edges["target"])
                    else "Company"
                )
            )

            col_left, col_right = st.columns(2)
            with col_left:
                st.markdown("**Top Connected Nodes**")
                st.dataframe(
                    degree_df.head(15),
                    use_container_width=True,
                    hide_index=True,
                )

            with col_right:
                st.markdown("**Network Summary**")
                summary_data = {
                    "Metric": [
                        "Companies",
                        "Unique Shareholders",
                        "Total Edges",
                        "Network Density",
                        "Avg Degree",
                    ],
                    "Value": [
                        metrics["num_companies"],
                        metrics["num_shareholders"],
                        metrics["num_edges"],
                        f"{metrics['density']:.4f}",
                        f"{2 * metrics['num_edges'] / max(G.number_of_nodes(), 1):.2f}",
                    ],
                }
                st.dataframe(
                    pd.DataFrame(summary_data),
                    use_container_width=True,
                    hide_index=True,
                )

    # ============ INTERPRETATION ============
    st.subheader("Interpretation & Insights")

    # Compute insights from full data
    if not edges.empty and not shareholders.empty:
        top_shareholders = (
            edges.groupby("target")
            .agg(
                company_count=("source", "nunique"),
                avg_holding=("holding_percent", "mean"),
            )
            .sort_values("company_count", ascending=False)
            .head(10)
            .reset_index()
        )
        top_shareholders.columns = [
            "Shareholder", "Connected Companies", "Avg Holding %"
        ]

        st.markdown("### Which shareholders connect to the most SET50 companies?")
        st.dataframe(top_shareholders, use_container_width=True, hide_index=True)
        st.markdown(
            "The table above shows shareholders that appear across multiple "
            "SET50 companies. Common cross-holding entities include Thai NVDR, "
            "South East Asia Nominees, and large financial institutions."
        )

        # Companies with concentrated ownership
        st.markdown("### Which companies have concentrated ownership?")
        top_concentrated = (
            shareholders[shareholders["shareholder_rank"] == 1]
            .sort_values("holding_percent", ascending=False)
            .head(10)[["symbol", "shareholder_name", "holding_percent"]]
        )
        top_concentrated.columns = ["Symbol", "Top Shareholder", "Holding %"]
        st.dataframe(top_concentrated, use_container_width=True, hide_index=True)
        st.markdown(
            "Companies with high top-shareholder concentration may have "
            "controlling or majority owners, which can influence corporate "
            "governance and decision-making."
        )

        # Network overview
        st.markdown("### Network Structure Overview")
        st.markdown(
            f"The network consists of **{metrics['num_companies']}** SET50 companies "
            f"connected to **{metrics['num_shareholders']}** unique major shareholders "
            f"through **{metrics['num_edges']}** relationships. "
            f"The network density of **{metrics['density']:.4f}** indicates "
            f"{'a relatively sparse' if metrics['density'] < 0.05 else 'a moderately dense'} "
            "network, meaning most shareholders are concentrated in specific "
            "companies rather than being widely distributed across the index."
        )

        if metrics["density"] < 0.05:
            st.markdown(
                "This sparsity reflects that the Thai stock market has "
                "relatively concentrated ownership — many companies have "
                "distinct, non-overlapping major shareholders. "
                "This is common in emerging markets where family-owned "
                "groups and strategic investors hold significant stakes."
            )

    # ============ DATA SOURCE ============
    st.subheader("Data Sources & Methodology")
    st.markdown("""
    **Data Sources:**
    - **SET50 Company List:** [Stock Exchange of Thailand - SET50 Overview](
        https://www.set.or.th/th/market/index/set50/overview)
    - **Major Shareholders:** SET stock quote pages (e.g., [ADVANC Example](
        https://www.set.or.th/th/market/product/stock/quote/ADVANC/major-shareholders))

    **Methodology:**
    1. Scrape SET50 stock symbols from the SET50 composition page using Playwright
       (to bypass Cloudflare anti-bot protection).
    2. For each of the 50 symbols, call the SET JSON API to retrieve the top 5
       major shareholders.
    3. Build a bipartite network: companies (blue nodes) → shareholders (orange nodes).
    4. Edge weights are based on the holding percentage.

    **Limitations:**
    - Data reflects the latest available filing date for each company.
    - Only the top 5 shareholders are included per company.
    - Some shareholder names may appear in different variations across companies.
    - Scraping respects the SET website terms of use with delays between requests.
    """)


if __name__ == "__main__":
    main()
