import os
from langchain_openai import ChatOpenAI
from dotenv import load_dotenv
load_dotenv()
MODEL=os.getenv('AGENT_MODEL','gpt-4o-mini')
def get_llm(temperature:float=0.3):
    llm=ChatOpenAI(model=MODEL,temperature=temperature)
    return llm

