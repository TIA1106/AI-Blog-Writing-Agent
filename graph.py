
from langgraph.graph import StateGraph, START, END
from langgraph.types import Send

from state import BlogState

from nodes.router import router_node
from nodes.researcher import researcher_node
from nodes.orchestrator import orchestrator_node
from nodes.worker import worker_node
from nodes.reducer import reducer_node
from nodes.research_strategy import research_strategy_node

# ROUTER DECISION

def route_after_router(state: BlogState):

    if state["research_needed"]:
        return "research_strategy"

    return "orchestrator"


# ASSIGN PARALLEL WORKERS

def assign_workers(state: BlogState):

    tasks = state["plan"]["tasks"]

    return [
        Send(
            "worker",
            {
                "topic": state["topic"],
                "task": task,
                "search_results": state.get("search_results", [])
            }
        )
        for task in tasks
    ]


# BUILD MAIN GRAPH

builder = StateGraph(BlogState)

builder.add_node("router", router_node)
builder.add_node("research_strategy", research_strategy_node)
builder.add_node("researcher", researcher_node)
builder.add_node("orchestrator", orchestrator_node)
builder.add_node("worker", worker_node)
builder.add_node("reducer", reducer_node)


# MAIN FLOW

builder.add_edge(START, "router")

builder.add_conditional_edges(
    "router",
    route_after_router
)

builder.add_edge(
    "research_strategy",
    "researcher"
)

builder.add_edge(
    "researcher",
    "orchestrator"
)

builder.add_conditional_edges(
    "orchestrator",
    assign_workers
)
builder.add_edge(
    "research_strategy",
    "researcher"
)
builder.add_edge(
    "worker",
    "reducer"
)

builder.add_edge(
    "reducer",
    END
)


# COMPILE GRAPH

app = builder.compile()
