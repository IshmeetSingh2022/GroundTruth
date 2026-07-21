from typing import TypedDict,Annotated
import operator

def add_unique_notes(existing:list,new:list):
    seen = {(n["fact"], n["source_url"]) for n in existing}
    merged=list(existing)
    for n in new:
        key=(n['fact'],n['source_url'])
        if key not in seen:
            seen.add(key)
            merged.append(n)
    return merged

class Notes(TypedDict):
    fact:str
    source_url:str
    source_type:str
    quality:int

class ResearchState(TypedDict):
    question:str
    sub_questions:list[str]
    notes:Annotated[list[Notes],add_unique_notes]
    targets: list[str]
    draft:str
    critique:str
    confidence:float
    confidence_reason:str
    needs_more_research:bool
    revision_count:int
    log:Annotated[list[str],operator.add]