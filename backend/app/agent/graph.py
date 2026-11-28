"""Compiled LangGraph Workflow for OpportunityOps Autonomous Agent."""
from langgraph.graph import StateGraph, END
from app.agent.state import OpportunityOpsState
from app.agent.nodes import (
    trigger_node,
    source_discovery_node,
    opportunity_extraction_node,
    data_validation_node,
    deduplication_node,
    eligibility_evaluation_node,
    semantic_matching_node,
    opportunity_ranking_node,
    application_preparation_node,
    human_approval_node,
    browser_execution_node,
    verify_result_node,
    application_tracking_node
)


def approval_router(state: OpportunityOpsState) -> str:
    """Decide whether to proceed to browser execution or pause/end for human approval."""
    if state.get("is_stopped"):
        return END
    if state.get("approval_status") == "APPROVED":
        return "BROWSER_EXECUTION"
    return END


def build_opportunityops_graph():
    graph = StateGraph(OpportunityOpsState)

    graph.add_node("TRIGGER", trigger_node)
    graph.add_node("DISCOVER", source_discovery_node)
    graph.add_node("EXTRACT", opportunity_extraction_node)
    graph.add_node("VALIDATE", data_validation_node)
    graph.add_node("DEDUPLICATE", deduplication_node)
    graph.add_node("CHECK_ELIGIBILITY", eligibility_evaluation_node)
    graph.add_node("MATCH_AND_RANK", semantic_matching_node)
    graph.add_node("OPPORTUNITY_RANKING", opportunity_ranking_node)
    graph.add_node("PREPARE_APPLICATION", application_preparation_node)
    graph.add_node("HUMAN_APPROVAL", human_approval_node)
    graph.add_node("BROWSER_EXECUTION", browser_execution_node)
    graph.add_node("VERIFY_RESULT", verify_result_node)
    graph.add_node("TRACK_APPLICATION", application_tracking_node)

    graph.set_entry_point("TRIGGER")
    graph.add_edge("TRIGGER", "DISCOVER")
    graph.add_edge("DISCOVER", "EXTRACT")
    graph.add_edge("EXTRACT", "VALIDATE")
    graph.add_edge("VALIDATE", "DEDUPLICATE")
    graph.add_edge("DEDUPLICATE", "CHECK_ELIGIBILITY")
    graph.add_edge("CHECK_ELIGIBILITY", "MATCH_AND_RANK")
    graph.add_edge("MATCH_AND_RANK", "OPPORTUNITY_RANKING")
    graph.add_edge("OPPORTUNITY_RANKING", "PREPARE_APPLICATION")
    graph.add_edge("PREPARE_APPLICATION", "HUMAN_APPROVAL")

    graph.add_conditional_edges(
        "HUMAN_APPROVAL",
        approval_router,
        {
            "BROWSER_EXECUTION": "BROWSER_EXECUTION",
            END: END
        }
    )

    graph.add_edge("BROWSER_EXECUTION", "VERIFY_RESULT")
    graph.add_edge("VERIFY_RESULT", "TRACK_APPLICATION")
    graph.add_edge("TRACK_APPLICATION", END)

    return graph.compile()


opportunityops_app = build_opportunityops_graph()
create_opportunityops_graph = build_opportunityops_graph
