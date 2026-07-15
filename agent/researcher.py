from pydantic import BaseModel,Field
from agent.state import Notes,ResearchState
from langchain_core.messages import SystemMessage,HumanMessage,ToolMessage
from agent.llm import get_llm
from agent.tools import RESEARCH_TOOLS
from agent.classifier import classify_urls, classify_source

max_iterations=8


RESEARCHER_SYSTEM = """You are a research worker investigating one sub-question.
Strategy: search first with a short focused query; scan the results; fetch the
2-3 most promising pages; refine your search if needed. Prefer authoritative
sources. Stop when you have enough facts to answer the sub-question well —
do not keep searching for perfection."""


class RawNote(BaseModel):
    fact: str = Field(description="One key fact learned, in your own words.")
    source_url: str = Field(description="The exact URL this fact came from.")

class ExtractedNotes(BaseModel):
    notes:list[RawNote]=Field(
        description="Key facts learned from the pages you read. Only include "
                    "facts actually supported by fetched content."
    )

tools_by_name={ t.name:t for t in RESEARCH_TOOLS}
def research_sub_question(sub_question:str,main_question:str):
    llm=get_llm(temperature=0.3).bind_tools(RESEARCH_TOOLS)
    messages=[
        SystemMessage(content=RESEARCHER_SYSTEM),
         HumanMessage(content=f"Main question: {main_question}\n"
                             f"Your sub-question: {sub_question}")
    ]
    log = [f"Researching: {sub_question}"]
    fetched_urls=set()
    productive_calls=0
    consecutive_failures=0
    flag=False
    while  productive_calls<max_iterations:
        res=llm.invoke(messages)
        messages.append(res)
        if not res.tool_calls:
            break
        for call in res.tool_calls:
            tool_fn=tools_by_name[call['name']]
            result=tool_fn.invoke(call['args'])
            log.append(f"  Tool: {call['name']}({call['args']}) -> {str(result)[:150]}")
            messages.append(ToolMessage(content=str(result), tool_call_id=call["id"]))
            failed = str(result).startswith("Could not fetch") or "not accessible" in str(result)
            if failed:
                consecutive_failures += 1     # budget NAHI kata — free retry
            else:
                consecutive_failures = 0
                productive_calls += 1         # sirf ab budget kharch hua
                if call["name"] == "fetch_page":
                    fetched_urls.add(call["args"]["url"])
            if consecutive_failures >= 3:
                log.append("  Stopping: 3 consecutive fetch failures")
                flag=True
                break
        if flag:
            break

    extractor=get_llm(temperature=0).with_structured_output(ExtractedNotes)
    messages.append(HumanMessage(
        content="Extract the key facts you learned as notes. "
                "Every fact must include the exact source_url it came from."))
    extracted = extractor.invoke(messages)

    notes=[]
    
    classify_urls([n.source_url for n in extracted.notes  if n.source_url  in fetched_urls])
    for n in extracted.notes:
        if n.source_url not in fetched_urls:
            continue 
        stype, weight = classify_source(n.source_url)
        notes.append(Notes(fact=n.fact, source_url=n.source_url,
                          source_type=stype, quality=weight))
    log.append(f"  Saved {len(notes)} notes for: {sub_question}")
    return notes, log

def researcher(state: ResearchState) -> dict:
    all_notes, all_logs = [], []
    for sq in state["sub_questions"]:
        notes, log = research_sub_question(sq, state["question"])
        all_notes.extend(notes)
        all_logs.extend(log)
    return {"notes": all_notes, "log": all_logs}  

if __name__ == "__main__":
    notes, log = research_sub_question(
        "What DSA topics appear most in Amazon fresher interviews?",
        "How should I prepare DSA for Amazon fresher interviews?")
    print("\n".join(log))
    print("\n--- NOTES ---")
    for n in notes:
        print(f"[{n['quality']}] {n['source_type']:<14} {n['fact'][:90]}")
        print(f"      {n['source_url']}")
      
                     



