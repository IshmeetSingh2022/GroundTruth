from agent.state import ResearchState
from pydantic import BaseModel,Field
from agent.llm import get_llm
from langchain_core.prompts import ChatPromptTemplate

class ResearchPlan(BaseModel):
    reasoning:str=Field(
        description="One short paragraph:how you decided to break down the question"
    )
    sub_questions:list[str]=Field(
        min_length=3,
        max_length=5,
        description="3-5 focused,independently-researchable questions"
    )

llm=get_llm()
prompt=ChatPromptTemplate.from_messages([
("system",
     "You are the planning module of a research agent.\n\n"
     "Break the user's research question into 3-5 focused sub-questions such that:\n"
     "- Each sub-question can be researched independently via web search.\n"
     "- Together they cover the main dimensions of the question (facts, "
     "trade-offs, counterarguments, and recent developments where relevant).\n"
     "- Each is specific enough to produce useful search queries, not vague themes."),
    ("user", "Research question: {question}"),])
    
                          
def planner(state: ResearchState):
    llm = get_llm(temperature=0.3)    
    structured_llm= prompt|llm.with_structured_output(ResearchPlan) 
    plan = structured_llm.invoke({"question": state["question"]})
    return {
        'sub_questions': plan.sub_questions,
        'revision_count': 0,
        'log': [f"Planner created {len(plan.sub_questions)} sub-questions: {'; '.join(plan.sub_questions)}"],
    }

