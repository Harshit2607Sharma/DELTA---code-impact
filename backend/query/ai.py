import os
from typing import Optional, List
from pydantic import PrivateAttr

from langchain.llms.base import LLM
from langchain.chains import GraphCypherQAChain
from langchain.chains import LLMChain
from langchain.prompts import PromptTemplate
from langchain_community.graphs import Neo4jGraph

from azure.ai.inference import ChatCompletionsClient
from azure.ai.inference.models import SystemMessage, UserMessage
from azure.core.credentials import AzureKeyCredential

from dotenv import load_dotenv
load_dotenv()

NEO4J_URI      = os.getenv("NEO4J_URI")
NEO4J_USERNAME = os.getenv("NEO4J_USERNAME")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD")
AZURE_API_KEY  = os.getenv("AZURE_OPENAI_API_KEY")


# === STEP 1: Define Custom LangChain-Compatible Azure LLaMA LLM ===
class AzureLlamaLLM(LLM):
    model: str = "Llama-3.3-70B-Instruct"
    temperature: float = 0.8
    max_tokens: int = 4096
    top_p: float = 0.95
    system_prompt: str = "You are a helpful assistant that converts natural language questions into Cypher queries."

    _client: ChatCompletionsClient = PrivateAttr()

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        api_key = os.getenv("AZURE_OPENAI_API_KEY")
        if not api_key:
            raise ValueError("AZURE_OPENAI_API_KEY environment variable is not set.")
        self._client = ChatCompletionsClient(
            endpoint="https://models.inference.ai.azure.com",
            credential=AzureKeyCredential(api_key),
        )

    def _call(self, prompt: str, stop: Optional[List[str]] = None) -> str:
        try:
            response = self._client.complete(
                messages=[
                    SystemMessage(self.system_prompt),
                    UserMessage(prompt),
                ],
                model=self.model,
                temperature=self.temperature,
                max_tokens=self.max_tokens,
                top_p=self.top_p,
                stop=stop,
            )
            return response.choices[0].message.content.strip()
        except Exception as e:
            print(f"[ERROR] Azure LLaMA call failed: {e}")
            return "[ERROR] LLaMA response generation failed."

    @property
    def _llm_type(self) -> str:
        return "azure_llama"


# === STEP 2: Prompt Template ===
qa_template = """
You are an intelligent Cypher translator and Graph Data Analyst.
Generate Cypher query for the question using the given schema.
Make sure to cover all relevant nodes and relationships.
Produce a Cypher query that is efficient and optimized for the Neo4j database.
You are given a schema of the Neo4j graph database and a natural language question.
The schema is a description of the nodes, relationships, and properties in the graph database.
Do not return relationships that are not relevant to the question.
Schema:
{schema}

Question:
{query}

Cypher query:
"""

QA_PROMPT = PromptTemplate(
    input_variables=["schema", "query"],
    template=qa_template,
)

# === STEP 3: Connect to Neo4j Graph ===
graph = Neo4jGraph(
    url=NEO4J_URI,
    username=NEO4J_USERNAME,
    password=NEO4J_PASSWORD,
)

# === STEP 4: Initialize Custom LLM ===
llm = AzureLlamaLLM()

# === STEP 5: Build the GraphCypherQAChain ===
chain = GraphCypherQAChain.from_llm(
    llm=llm,
    graph=graph,
    verbose=True,
    cypher_prompt=QA_PROMPT,
    return_intermediate_steps=True,
    allow_dangerous_requests=True,
)

refinement_prompt = PromptTemplate.from_template("""
You are a data analyst reviewing Neo4j graph query results.

Original User Question:
{question}

Raw Query Result:
{raw_result}

Please summarize the results in a concise and user-friendly format.
""")


# === STEP 6: Process a Question ===
def process_question(question: str):
    result = chain.invoke({"schema": graph.schema, "query": question})
    print("\nGenerated Cypher Query:\n", result['intermediate_steps'][0])
    raw_result = result
    refined_chain = LLMChain(llm=llm, prompt=refinement_prompt, verbose=True)
    refined_chain_input = {"question": question, "raw_result": raw_result}
    refined_result = refined_chain.invoke(refined_chain_input)
    print("\nRefined Result:\n", refined_result['text'])
    return refined_result['text']


# === STEP 7: Test the Full Setup ===
if __name__ == "__main__":
    test_question = "function that clear_graph function calls"
    process_question(test_question)
