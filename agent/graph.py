import os
import psycopg
from dotenv import load_dotenv
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.postgres import PostgresSaver
from agent.state import ResearchState
from agent.planner import planner
from agent.researcher import prepare_research, dispatch_research, research_worker
from agent.writer import writer
from agent.critic import critic, route_after_critic

load_dotenv()

def finalize(state: ResearchState) -> dict:
    return {"log": [f"Finalized: confidence {state['confidence']:.0%} "
                    f"after {state['revision_count']} critic pass(es), "
                    f"{len(state['notes'])} notes used."]}

DB_URI = os.getenv("DATABASE_URL").replace("postgresql+asyncpg", "postgresql")
connection = psycopg.connect(DB_URI, autocommit=True)
checkpointer = PostgresSaver(connection)
checkpointer.setup()

graph = StateGraph(ResearchState)

graph.add_node("planner", planner)
graph.add_node("prepare_research", prepare_research)
graph.add_node("research_worker", research_worker)
graph.add_node("writer", writer)
graph.add_node("critic", critic)
graph.add_node("finalize", finalize)

graph.add_edge(START, "planner")
graph.add_edge("planner", "prepare_research")
graph.add_conditional_edges("prepare_research", dispatch_research, ["research_worker"])
graph.add_edge("research_worker", "writer")
graph.add_edge("writer", "critic")
graph.add_conditional_edges("critic", route_after_critic,
                        {"finalize": "finalize",
                         "researcher": "prepare_research",
                         "writer": "writer"})
graph.add_edge("finalize", END)

app = graph.compile(checkpointer=checkpointer)