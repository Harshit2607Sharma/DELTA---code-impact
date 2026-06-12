import os
import re
from typing import Optional, List

from dotenv import load_dotenv
from langchain_community.graphs import Neo4jGraph
from langchain_community.chains.graph_qa.cypher import GraphCypherQAChain
from langchain.llms.base import LLM
from langchain.prompts import PromptTemplate
from langchain.chains import LLMChain
from openai import OpenAI
from sklearn.metrics.pairwise import cosine_similarity
from sentence_transformers import SentenceTransformer
import numpy as np

load_dotenv()

NEO4J_URI = os.getenv("NEO4J_URI")
NEO4J_USERNAME = os.getenv("NEO4J_USERNAME")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD")

graph = Neo4jGraph(
    url=NEO4J_URI,
    username=NEO4J_USERNAME,
    password=NEO4J_PASSWORD
)

# ─── LLM wrapper ──────────────────────────────────────────────────────────────

class GitHubAzureOpenAILLM(LLM):
    base_url: str = "https://models.inference.ai.azure.com"
    api_key: str = os.getenv("AZURE_OPENAI_API_KEY", "")
    model: str = "Llama-3.3-70B-Instruct"
    temperature: float = 1.0
    max_tokens: int = 4096

    def _call(self, prompt: str, stop: Optional[List[str]] = None) -> str:
        client = OpenAI(base_url=self.base_url, api_key=self.api_key)
        response = client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": ""},
                {"role": "user", "content": prompt}
            ],
            temperature=self.temperature,
            max_tokens=self.max_tokens,
            top_p=0.1,
        )
        return response.choices[0].message.content

    @property
    def _llm_type(self) -> str:
        return "github-azure-openai"


llm = GitHubAzureOpenAILLM()
embedder = SentenceTransformer("all-MiniLM-L6-v2")

# ─── Prompt templates — two variants: full analysis vs impact analysis ─────────

# Used in full analysis mode — general code structure queries
FULL_INITIAL_PROMPT = PromptTemplate.from_template("""
You are an expert Cypher query generator for Neo4j and a code analysis assistant.
Understand the user question and generate a Cypher query to answer it.

## Schema
{schema}

## Question
{query}

Rules:
- Use only the schema provided. All labels are UPPERCASE. All attributes are lowercase.
- Return only name and path attributes unless explicitly asked for more.
- Return only the Cypher query inside triple backticks like ```cypher ... ```
""")

# Used in impact analysis mode — the graph contains MODIFIED / ADDED / DELETED
# nodes and MODIFIED edges between old and new versions of changed functions.
# The LLM is explicitly told about these node types so it can answer
# blast-radius and breakage questions correctly.
IMPACT_INITIAL_PROMPT = PromptTemplate.from_template("""
You are an expert Cypher query generator for Neo4j specialising in code change impact analysis.
The graph you are querying has been built from a diff of changed files.

## Important node types in this impact graph
- Nodes with label MODIFIED: functions or classes that were changed.
- Nodes with label ADDED: functions or classes that are new.
- Nodes with label DELETED: functions or classes that were removed.
- MODIFIED edges connect the old version of a node to its new version.
- CALLS, IMPORTS, INHERITS, INSTANTIATES edges show downstream dependencies.

## Your job
Given the question, generate a Cypher query that traces the impact of these changes —
for example, which functions call a MODIFIED node, which classes inherit from a MODIFIED
class, or what is the full downstream blast radius of the changed files.

## Schema
{schema}

## Question
{query}

Rules:
- Use only the schema provided. All labels are UPPERCASE. All attributes are lowercase.
- Prefer traversing CALLS, IMPORTS, INHERITS edges outward from MODIFIED/ADDED/DELETED nodes
  to surface downstream breakage.
- Return only name and path attributes unless explicitly asked for more.
- Return only the Cypher query inside triple backticks like ```cypher ... ```
""")

# Vector search fallback — used in both modes when initial Cypher returns nothing
VECTOR_CYPHER_PROMPT = PromptTemplate.from_template("""
You are an expert Cypher query generator for Neo4j.

## Task
- Use the exact function name provided in the pattern below when writing the query.
- Never substitute names from the user question — always use the pattern.

## Schema
{schema}

## User Question
{query}

## Exact node name to use (from vector search)
{pattern}

Return only the Cypher query inside triple backticks like ```cypher ... ```
""")

# Refinement — shared between both modes
FULL_REFINEMENT_PROMPT = PromptTemplate.from_template("""
You are a code analysis assistant reviewing Neo4j graph query results.

Original question: {question}
Raw query result: {raw_result}

Summarise the results clearly and concisely.
Return only names and paths unless the user asked for more detail.
""")

IMPACT_REFINEMENT_PROMPT = PromptTemplate.from_template("""
You are a code impact analysis assistant reviewing Neo4j graph query results.

The graph was built from a set of changed files. Nodes labelled MODIFIED, ADDED, or DELETED
represent changed code entities. CALLS / IMPORTS / INHERITS edges show downstream dependencies.

Original question: {question}
Raw query result: {raw_result}

Summarise which functions, classes, or files are affected by the change.
Focus on blast radius — what breaks, what needs to be updated, what the caller chain looks like.
Return only names and paths unless the user asked for more detail.
""")

# ─── Utilities ────────────────────────────────────────────────────────────────

def extract_cypher_query(llm_response: str) -> Optional[str]:
    pattern = r"```cypher(.*?)```"
    match = re.search(pattern, llm_response, re.DOTALL)
    if match:
        cypher_query = match.group(1).strip()
        print(f"[INFO] Extracted Cypher:\n{cypher_query}")
        return cypher_query
    print("[WARN] No Cypher query found in LLM response.")
    return None


def cos_similarity(vec1, vec2):
    vec1 = np.array(vec1).reshape(1, -1)
    vec2 = np.array(vec2).reshape(1, -1)
    return cosine_similarity(vec1, vec2)[0][0]


def get_pattern_from_vector_search(question: str) -> Optional[str]:
    """Fetch all embedded nodes from Neo4j and return the name of the most similar one."""
    try:
        query_embedding = embedder.encode(question).tolist()
        nodes = graph.query("""
            MATCH (n:NODE)
            WHERE n.embedding IS NOT NULL
            RETURN n.name AS name, n.embedding AS embedding
        """)
        if not nodes:
            return None

        similarities = [
            (node["name"], cos_similarity(query_embedding, node["embedding"]))
            for node in nodes
        ]
        similarities.sort(key=lambda x: x[1], reverse=True)
        best = similarities[0][0] if similarities else None
        print(f"[INFO] Best vector match: {best}")
        return best
    except Exception as e:
        print(f"[ERROR] Vector search failed: {e}")
        return None

# ─── Core processing ──────────────────────────────────────────────────────────

def _run_cypher_and_refine(question: str, cypher_query: str, mode: str) -> str:
    """Execute a Cypher query and run the refinement step."""
    refinement_prompt = IMPACT_REFINEMENT_PROMPT if mode == "impact" else FULL_REFINEMENT_PROMPT

    graph_cypher_chain = GraphCypherQAChain.from_llm(
        graph=graph,
        cypher_query=cypher_query,
        llm=llm,
        qa_llm=llm,
        verbose=True,
        allow_dangerous_requests=True,
    )
    raw_result = graph_cypher_chain.invoke(query=cypher_query)
    print(f"[INFO] Raw result: {raw_result}")

    if "I don't know the answer" in str(raw_result):
        return raw_result

    refined_chain = LLMChain(llm=llm, prompt=refinement_prompt, verbose=True)
    refined = refined_chain.invoke({"question": question, "raw_result": raw_result})

    if isinstance(refined, dict) and "text" in refined:
        return refined["text"].strip()
    elif isinstance(refined, str):
        return refined.strip()
    return "[ERROR] Failed to refine result."


def _initial_attempt(question: str, mode: str) -> str:
    """First pass: generate Cypher directly from the schema and question."""
    initial_prompt = IMPACT_INITIAL_PROMPT if mode == "impact" else FULL_INITIAL_PROMPT
    chain = LLMChain(llm=llm, prompt=initial_prompt, verbose=True)

    result = chain.invoke({"schema": graph.schema, "query": question})
    llm_response = result["text"].strip() if isinstance(result, dict) else result.strip()

    cypher_query = extract_cypher_query(llm_response)
    if not cypher_query:
        return "[ERROR] Failed to extract Cypher query."

    return _run_cypher_and_refine(question, cypher_query, mode)


def _vector_fallback(question: str, mode: str) -> str:
    """Second pass: use vector search to find the best matching node name, then retry."""
    pattern = get_pattern_from_vector_search(question)
    if not pattern:
        return "[ERROR] No pattern found from vector search."

    chain = LLMChain(llm=llm, prompt=VECTOR_CYPHER_PROMPT, verbose=True)
    result = chain.invoke({"schema": graph.schema, "query": question, "pattern": pattern})
    llm_response = result["text"].strip() if isinstance(result, dict) else result.strip()

    cypher_query = extract_cypher_query(llm_response)
    if not cypher_query:
        return "[ERROR] Failed to extract Cypher query from vector fallback."

    return _run_cypher_and_refine(question, cypher_query, mode)


def process_question(question: str, mode: str = "full") -> str:
    """
    Main entry point called by api.py.
    mode="full"   → uses full-analysis prompts (general code structure queries)
    mode="impact" → uses impact-analysis prompts (blast radius, MODIFIED nodes, breakage)
    Two-stage pipeline: direct Cypher first, vector search fallback if needed.
    """
    try:
        initial_result = _initial_attempt(question, mode)
        print(f"[INFO] Initial result: {initial_result}")

        if "I don't know the answer" in initial_result:
            print("[INFO] Falling back to vector search.")
            return _vector_fallback(question, mode)

        return initial_result

    except Exception as e:
        print(f"[ERROR] process_question failed: {e}")
        return "[ERROR] Could not process the question."


if __name__ == "__main__":
    example = "What functions are affected by the changed files?"
    print(process_question(example, mode="impact"))
