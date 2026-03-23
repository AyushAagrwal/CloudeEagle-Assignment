import json
import re
import os
from typing import TypedDict
from dotenv import load_dotenv
from langgraph.graph import StateGraph, START, END
from langchain_groq import ChatGroq
from langchain_core.messages import HumanMessage
from tools import get_country_data, extract_fields

load_dotenv()

api_key = os.getenv("GROQ_API_KEY")
if not api_key:
    raise ValueError("Set a valid GROQ_API_KEY in your .env file")

llm = ChatGroq(model="openai/gpt-oss-20b", temperature=0.1, api_key=api_key)


class AgentState(TypedDict):
    user_query: str
    country: str
    fields: list[str]
    api_data: dict
    answer: str
    error: str


INTENT_PROMPT = """You are a helpful assistant. Extract the country name and requested information fields from the user's question.

Available fields: capital, population, area, region, subregion, languages, currencies, timezones, flag, borders, continent

Respond ONLY with valid JSON in this exact format:
{{"country": "<country name>", "fields": ["<field1>", "<field2>"]}}

If the user asks a general question about a country without specifying fields, include these default fields: capital, population, region, languages, currencies.

If you cannot identify a country, respond with:
{{"country": "", "fields": []}}

User question: {query}"""


SYNTHESIS_PROMPT = """You are a helpful assistant that answers questions about countries.

User asked: {query}

Here is the data from the API:
{data}

Write a clear, concise, and friendly answer to the user's question using ONLY the data provided above. Do not make up any information. If a piece of data is missing, say so."""


def identify_intent(state: AgentState) -> dict:
    try:
        prompt = INTENT_PROMPT.format(query=state["user_query"])
        response = llm.invoke([HumanMessage(content=prompt)])
        content = response.content.strip()

        # try to extract JSON from the response
        json_match = re.search(r'\{.*\}', content, re.DOTALL)
        if json_match:
            parsed = json.loads(json_match.group())
        else:
            parsed = json.loads(content)

        country = parsed.get("country", "").strip()
        fields = parsed.get("fields", [])

        if not country:
            return {"country": "", "fields": [], "error": "I couldn't identify a country in your question. Please mention a country name."}

        return {"country": country, "fields": fields, "error": ""}

    except json.JSONDecodeError:
        # fallback: try to find a country name in the LLM response
        return {"country": "", "fields": [], "error": "I had trouble understanding your question. Please try rephrasing it with a clear country name."}
    except Exception:
        return {"country": "", "fields": [], "error": "AI service is temporarily unavailable. Please try again later."}


def fetch_country_data(state: AgentState) -> dict:
    if state.get("error"):
        return {}

    raw_data = get_country_data(state["country"])

    if "error" in raw_data:
        return {"error": raw_data["error"], "api_data": {}}

    fields = state["fields"] if state["fields"] else ["capital", "population", "region", "languages", "currencies"]
    extracted = extract_fields(raw_data, fields)

    return {"api_data": extracted, "error": ""}


def synthesize_answer(state: AgentState) -> dict:
    if state.get("error"):
        return {"answer": state["error"]}

    try:
        prompt = SYNTHESIS_PROMPT.format(
            query=state["user_query"],
            data=json.dumps(state["api_data"], indent=2)
        )
        response = llm.invoke([HumanMessage(content=prompt)])
        return {"answer": response.content}

    except Exception:
        return {"answer": "I found the data but had trouble generating a response. Please try again."}


def build_agent():
    graph = StateGraph(AgentState)

    graph.add_node("identify_intent", identify_intent)
    graph.add_node("fetch_country_data", fetch_country_data)
    graph.add_node("synthesize_answer", synthesize_answer)

    graph.add_edge(START, "identify_intent")
    graph.add_edge("identify_intent", "fetch_country_data")
    graph.add_edge("fetch_country_data", "synthesize_answer")
    graph.add_edge("synthesize_answer", END)

    return graph.compile()


agent = build_agent()
