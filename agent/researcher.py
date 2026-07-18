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
            failed = str(result).startswith("[NO-CONTENT]")
            if failed:
                consecutive_failures += 1     
            else:
                consecutive_failures = 0
                productive_calls += 1        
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
    if state.get("critique"):
        targets = [f"Fill this research gap: {issue}"
                   for issue in state["critique"].split("\n") if issue.strip()]
        all_logs = [f"Targeted re-research: {len(targets)} gap(s) from critique"]

    else:
      targets=state['sub_questions']
      all_logs=[]
    
    for t in targets:
        notes, log = research_sub_question(t, state["question"])
        all_notes.extend(notes)
        all_logs.extend(log)
    
    existing = {(n["fact"], n["source_url"]) for n in state.get("notes", [])}
    unique=[]
    for n in all_notes:
        key = (n["fact"], n["source_url"])
        if key not in existing:
            existing.add(key)
            unique.append(n)
    all_logs.append(f"Dedup: {len(all_notes)} notes -> {len(unique)} unique kept")
    return {"notes": unique, "log": all_logs}  


                     



