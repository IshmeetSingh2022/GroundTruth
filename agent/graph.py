from langgraph.graph import StateGraph,START,END
from agent.state import ResearchState
from agent.planner import planner
from agent.researcher import prepare_research, dispatch_research, research_worker
from agent.writer import writer
from agent.critic import critic, route_after_critic
from langgraph.checkpoint.postgres import PostgresSaver
import psycopg

def finalize(state: ResearchState) -> dict:
    return {"log": [f"Finalized: confidence {state['confidence']:.0%} "
                    f"after {state['revision_count']} critic pass(es), "
                    f"{len(state['notes'])} notes used."]}


graph=StateGraph(ResearchState)
DB_URI = "postgresql://postgres:postgres@localhost:5433/groundtruth"

connection = psycopg.connect(DB_URI, autocommit=True)  
checkpointer = PostgresSaver(connection)
checkpointer.setup()

graph.add_node("planner",planner)
graph.add_node("prepare_research",prepare_research)
graph.add_node('research_worker',research_worker)
graph.add_node("writer",writer)
graph.add_node("critic",critic)
graph.add_node("finalize",finalize)

graph.add_edge(START,'planner')
graph.add_edge('planner','prepare_research')
graph.add_conditional_edges('prepare_research',dispatch_research,[
    'research_worker'
])
graph.add_edge("research_worker", "writer")
graph.add_edge('writer','critic')

graph.add_conditional_edges("critic", route_after_critic,
                        {"finalize": "finalize",
                         "researcher": "prepare_research",
                         "writer": "writer"})

graph.add_edge('finalize',END)
app=graph.compile()

