from langgraph.graph import StateGraph,START,END
from agent.state import ResearchState
from agent.planner import planner
from agent.researcher import researcher
from agent.writer import writer
from agent.critic import critic, route_after_critic

def finalize(state: ResearchState) -> dict:
    return {"log": [f"Finalized: confidence {state['confidence']:.0%} "
                    f"after {state['revision_count']} critic pass(es), "
                    f"{len(state['notes'])} notes used."]}


graph=StateGraph(ResearchState)

graph.add_node("planner",planner)
graph.add_node("researcher",researcher)
graph.add_node("writer",writer)
graph.add_node("critic",critic)
graph.add_node("finalize",finalize)

graph.add_edge(START,'planner')
graph.add_edge('planner','researcher')
graph.add_edge('researcher','writer')
graph.add_edge('writer','critic')

graph.add_conditional_edges("critic", route_after_critic,
                        {"finalize": "finalize",
                         "researcher": "researcher",
                         "writer": "writer"})

graph.add_edge('finalize',END)
app=graph.compile()

