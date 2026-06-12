import unittest
from unittest.mock import patch, MagicMock
import os
import sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../../backend')))
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../../backend/query')))

from backend.query.ai import (
    AzureLlamaLLM,
    process_question
)

# All credentials are read from environment variables.
# Set NEO4J_URI, NEO4J_USERNAME, NEO4J_PASSWORD, AZURE_OPENAI_API_KEY in your .env file.
# Never hardcode credentials in test files.

class TestNeo4jConfiguration(unittest.TestCase):
    @patch('langchain_community.graphs.Neo4jGraph')
    def test_neo4j_graph_initialization(self, mock_neo4j_graph_class):
        os_environ_patcher = patch.dict(os.environ, {
            "NEO4J_URI":      os.getenv("NEO4J_URI", "neo4j+s://test.databases.neo4j.io"),
            "NEO4J_USERNAME": os.getenv("NEO4J_USERNAME", "neo4j"),
            "NEO4J_PASSWORD": os.getenv("NEO4J_PASSWORD", "test_password"),
        })
        os_environ_patcher.start()

        mock_graph_instance = MagicMock()
        mock_neo4j_graph_class.return_value = mock_graph_instance

        graph_chain_patcher = patch('langchain_community.chains.graph_qa.cypher.GraphCypherQAChain')
        mock_graph_chain = graph_chain_patcher.start()

        try:
            import importlib
            import backend.query.ai
            importlib.reload(backend.query.ai)

            mock_neo4j_graph_class.assert_called_once_with(
                url=os.environ["NEO4J_URI"],
                username=os.environ["NEO4J_USERNAME"],
                password=os.environ["NEO4J_PASSWORD"],
            )
        finally:
            os_environ_patcher.stop()
            graph_chain_patcher.stop()


class TestAzureLlamaLLM(unittest.TestCase):
    def setUp(self):
        with patch.dict(os.environ, {"AZURE_OPENAI_API_KEY": "test_key"}):
            with patch('azure.ai.inference.ChatCompletionsClient'):
                self.llm = AzureLlamaLLM()

    def test_initialization(self):
        self.assertEqual(self.llm.model, "Llama-3.3-70B-Instruct")
        self.assertEqual(self.llm.temperature, 0.8)
        self.assertEqual(self.llm.max_tokens, 4096)
        self.assertEqual(self.llm._llm_type, "azure_llama")

    @patch('azure.ai.inference.ChatCompletionsClient')
    def test_call_method(self, mock_client_class):
        mock_client = MagicMock()
        mock_client_class.return_value = mock_client

        mock_message = MagicMock()
        mock_message.content = "Test response"
        mock_choice = MagicMock()
        mock_choice.message = mock_message
        mock_response = MagicMock()
        mock_response.choices = [mock_choice]
        mock_client.complete.return_value = mock_response

        with patch.dict(os.environ, {"AZURE_OPENAI_API_KEY": "test_key"}):
            llm = AzureLlamaLLM()
            llm._client = mock_client
            result = llm._call("Test prompt")

        self.assertEqual(result, "Test response")


class TestProcessQuestion(unittest.TestCase):
    @patch('backend.query.ai.chain')
    @patch('backend.query.ai.graph')
    def test_process_question_with_dict_result(self, mock_graph, mock_chain):
        mock_graph.schema = "Test schema"
        mock_chain.invoke.return_value = {
            'intermediate_steps': ['MATCH (n:FUNCTION) RETURN n'],
            'result': 'Function X calls minimized_angle'
        }

        with patch('backend.query.ai.LLMChain') as mock_llm_chain_class:
            mock_llm_chain = MagicMock()
            mock_llm_chain_class.return_value = mock_llm_chain
            mock_llm_chain.invoke.return_value = {'text': 'Function X calls minimized_angle'}

            result = process_question("Find all functions calling minimized_angle")
            self.assertEqual(result, 'Function X calls minimized_angle')


if __name__ == '__main__':
    unittest.main()
