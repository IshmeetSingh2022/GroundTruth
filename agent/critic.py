from langchain_core.prompts import ChatPromptTemplate
from pydantic import BaseModel, Field

from agent.llm import get_llm
from agent.state import ResearchState
from agent.writer import format_notes

CONFIDENCE_THRESHOLD = 0.8
MAX_REVISIONS = 2

class Critique(BaseModel):
    issues: list[str] = Field(
        description="Specific problems found in the draft. Empty list if none. "
                    "Each issue should say WHAT is wrong and WHERE."
    )
    needs_more_research: bool = Field(
        description="Root-cause diagnosis. True ONLY if the NOTES themselves lack "
                    "the evidence needed to fix the issues — e.g. a topic in the "
                    "question has zero supporting notes, or a major claim rests "
                    "only on quality 1-2 sources with nothing better available. "
                    "False if the needed facts EXIST in the notes but the draft "
                    "used, cited, or organized them poorly. "
                    "Examples: missing/invalid citations = False (writing). "
                    "Topic mentioned but no notes cover it = True (research). "
                    "Low-quality sources dominate AND no high-quality notes exist = True (research)."
    )
    confidence: float = Field(
        ge=0.0, le=1.0,
        description="How trustworthy is this report? Consider: claim support, "
                    "source count and quality weights, coverage, contradictions."
    )
    confidence_reason: str = Field(
        description="One short sentence justifying the score, e.g. "
                    "'9 sources, 4 high-weight, no contradictions'."
    )


critic_prompt = ChatPromptTemplate.from_messages([
    ("system",
     "You are a strict research auditor. You did NOT write this draft; "
     "your job is to find its weaknesses.\n\n"
     "Audit the draft against the notes on four dimensions:\n"
     "1. Grounding: is every factual claim supported by a cited note [n]? "
     "Flag claims with missing or invalid citation numbers.\n"
     "2. Coverage: check the draft against the PLANNED SUB-QUESTIONS. A "
     "sub-question with zero supporting notes is a research gap "
     "(needs_more_research=True), not a writing problem.\n"
     "3. Evidence quality: are major claims resting only on low-weight "
     "sources (quality 1-2)?\n"
     "4. Contradictions: do notes conflict, and does the draft handle it "
     "honestly?\n\n"
     "Be specific in issues. Do not invent problems if the draft is genuinely good."),
    ("user",
     "Question: {question}\n\n"
     "PLANNED SUB-QUESTIONS (coverage checklist):\n{sub_questions}\n\n"
     "NOTES:\n{notes}\n\nDRAFT:\n{draft}"),
])


def critic(state:ResearchState):
    question=state['question']
    notes=format_notes(state['notes'])
    draft=state['draft']
    llm=get_llm(temperature=0).with_structured_output(Critique)
    chain=critic_prompt|llm
    result=chain.invoke({
        'question':question,
        'notes':notes,
        'draft':draft,
        "sub_questions": "\n".join(f"- {q}" for q in state["sub_questions"]),
    })
    return{
    "critique": "\n".join(result.issues) if result.issues else "",
        "confidence": result.confidence,
        "confidence_reason": result.confidence_reason,
        "needs_more_research": result.needs_more_research,
        "revision_count": state["revision_count"] + 1,
        "log": [f"Critic: confidence {result.confidence:.0%} "
                f"({result.confidence_reason}); "
                f"{len(result.issues)} issue(s) found"],
    }

def route_after_critic(state:ResearchState):
    if state["confidence"] >= CONFIDENCE_THRESHOLD:
        return "finalize"
    if state["revision_count"] > MAX_REVISIONS:
        return "finalize"
    if state["needs_more_research"]:
        return "researcher"
    return "writer"
    

if __name__ == "__main__":
    from agent.researcher import research_sub_question
    from agent.writer import writer

    q = "How should I prepare DSA for Amazon fresher interviews?"
    notes, _ = research_sub_question(
        "What DSA topics appear most in Amazon fresher interviews?", q)
    w = writer({"question": q, "notes": notes, "draft": "", "critique": ""})
    c = critic({"question": q, "notes": notes, "draft": w["draft"],
                "revision_count": 0,
                "sub_questions": ["What DSA topics appear most in Amazon fresher interviews?"]})

    print(c["log"][0])
    print(notes)
    print(w['draft'])
    print("\nISSUES:")
    print(c["critique"] or "(none)")
    print(f"\nneeds_more_research: {c['needs_more_research']}")
    print("Route decision:", route_after_critic({
        "confidence": c["confidence"],
        "revision_count": c["revision_count"],
        "needs_more_research": c["needs_more_research"]}))