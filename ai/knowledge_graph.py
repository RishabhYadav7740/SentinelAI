import networkx as nx
import plotly.graph_objects as go


def figure(state):
    graph = nx.Graph()
    graph.add_node("Investigation")
    for candidate in state.get("candidates", []):
        code = candidate["code"]
        graph.add_edge("Investigation", code, label="observed error")
        graph.add_edge(code, candidate["cause"], label="possible cause")
        for doc in state["documents"]:
            if doc["id"] in candidate["citations"]:
                graph.add_edge(code, doc["document"], label="described by")
    pos = nx.spring_layout(graph, seed=42)
    xs, ys = [], []
    for a, b in graph.edges:
        xs.extend([pos[a][0], pos[b][0], None])
        ys.extend([pos[a][1], pos[b][1], None])
    return go.Figure(
        [
            go.Scatter(x=xs, y=ys, mode="lines", hoverinfo="none", line=dict(color="#7890a0")),
            go.Scatter(
                x=[pos[n][0] for n in graph],
                y=[pos[n][1] for n in graph],
                text=list(graph),
                mode="markers+text",
                textposition="top center",
                marker=dict(size=16, color="#21b6aa"),
            ),
        ]
    ).update_layout(showlegend=False, xaxis_visible=False, yaxis_visible=False)
