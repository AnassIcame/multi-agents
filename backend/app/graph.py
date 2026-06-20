"""
Graphe LangGraph pour LangGraph Studio et l'API FastAPI.
Visualisation et exécution du workflow multi-agents médical.
"""
from langgraph.graph import StateGraph, END

from .state import MedicalState
from .nodes.supervisor import supervisor_node
from .nodes.diagnostic_agent import diagnostic_agent_node
from .nodes.physician_review import physician_review_node
from .nodes.report_agent import report_agent_node


def route_from_supervisor(state: MedicalState) -> str:
    """Détermine le nœud vers lequel orienter le flux en fonction de state['next']."""
    return state.get("next", "diagnostic_agent")


def build_graph(checkpointer=None):
    """
    Compile le graphe LangGraph.

    - Sans checkpointer : pour LangGraph Studio (persistence gérée par la plateforme).
    - Avec checkpointer : pour l'API FastAPI standalone (ex. MemorySaver).
    """
    builder = StateGraph(MedicalState)

    # Enregistrement des nœuds
    builder.add_node("supervisor", supervisor_node)
    builder.add_node("diagnostic_agent", diagnostic_agent_node)
    builder.add_node("physician_review", physician_review_node)
    builder.add_node("report_agent", report_agent_node)

    # Point d'entrée du workflow
    builder.set_entry_point("supervisor")

    # Edges conditionnels depuis le superviseur
    builder.add_conditional_edges(
        "supervisor",
        route_from_supervisor,
        {
            "diagnostic_agent": "diagnostic_agent",
            "physician_review": "physician_review",
            "report_agent": "report_agent",
            "FINISH": END,
        }
    )

    # Les agents renvoient tous au superviseur pour décider de l'étape suivante
    builder.add_edge("diagnostic_agent", "supervisor")
    builder.add_edge("physician_review", "supervisor")
    builder.add_edge("report_agent", "supervisor")

    return builder.compile(checkpointer=checkpointer)


# ── Pour LangGraph Studio : pas de checkpointer custom (la plateforme gère la persistance) ──
graph = build_graph()
