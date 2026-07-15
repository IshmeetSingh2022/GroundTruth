from typing import TypedDict,Annotated
import operator

class Notes(TypedDict):
    fact:str
    source_url:str
    source_type:str
    quality:int

class ResearchState(TypedDict):
    question:str
    sub_questions:str
    notes:Annotated[list[Notes],operator.add]
    draft:str
    critique:str
    confidence:float
    confidence_reason:str
    needs_more_research:bool
    revision_count:int
    log:Annotated[list[str],operator.add]