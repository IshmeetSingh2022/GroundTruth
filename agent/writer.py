from langchain_core.prompts import ChatPromptTemplate
from agent.llm import get_llm
from agent.state import ResearchState

writer_prompt=ChatPromptTemplate.from_messages([
    ("system",
     "You are the writing module of a research agent.\n\n"
     "Write a well-structured report that answers the user's question using ONLY "
     "the provided notes. Rules:\n"
     "- Every factual claim must cite its source inline as [n], where n is the "
     "note number. Do not invent facts not present in the notes.\n"
     "- When notes conflict, prefer the note with the higher quality weight and "
     "mention the disagreement briefly.\n"
     "- Structure: short direct answer first, then sections covering each aspect, "
     "then a brief conclusion. Use clear headings.\n"
     "- If the notes are thin on some aspect, say so honestly instead of padding.\n\n"
     "If a previous draft and critique are provided, produce an improved draft "
     "that fixes every issue raised in the critique."),
    ("user", "{content}"),
])

def  format_notes(notes:list)->str:
    lines=[]
    for i,n in enumerate(notes,1):
        lines.append(f"""[{i}] (quality {n['quality']}, {n['source_type']}) 
                     {n['fact']}  — source: {n['source_url']}""")
    return "\n".join(lines)

def writer(state:ResearchState):
    chain=writer_prompt|get_llm(temperature=0.3)
    parts=[f"""Research_question:{state['question']}
            ,Notes:{format_notes(state['notes'])}
        """]
    if state.get('critique')and state.get('draft'):
        parts += ["", "PREVIOUS DRAFT:", state["draft"],
                  "", "CRITIQUE TO FIX:", state["critique"]]
    res=chain.invoke("\n".join(parts))
    mode = "Revised draft" if state.get("draft") else "First draft"
    return {
        'draft':res.content,
        'log':[f"Writer: {mode} written ({len(res.content)} chars, "
                    f"from {len(state['notes'])} notes)"]}
    
if __name__ == "__main__":
    from agent.researcher import research_sub_question
    notes, _ = research_sub_question(
        "What DSA topics appear most in Amazon fresher interviews?",
        "How should I prepare DSA for Amazon fresher interviews?")
    out = writer({"question": "How should I prepare DSA for Amazon fresher interviews?",
                  "notes": notes, "draft": "", "critique": ""})
    print(out["log"][0], "\n")
    print(out["draft"])

        
