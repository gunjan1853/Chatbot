from agent.tools.calculator import calculator
from agent.tools.web_open import web_open
from agent.tools.web_search import web_search

TOOLS = [calculator, web_search, web_open]

# name -> tool dict. LLM sirf naam bhejta hai, to lookup O(1) mein hota hai
TOOLS_BY_NAME = {t.name: t for t in TOOLS}