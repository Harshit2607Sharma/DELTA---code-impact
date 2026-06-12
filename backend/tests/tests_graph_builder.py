import unittest
from unittest.mock import patch, MagicMock
import os
import sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../../backend')))
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../../backend/codebase')))
from backend.codebase.buildgraph.graphbuild.graph_builder import GraphBuilder
from backend.codebase.buildgraph.graph.graph import Graph
from backend.codebase.buildgraph.graph.graph_environment import GraphEnvironment
from backend.codebase.buildgraph.code_references.lsp_helper import LspQueryHelper
from backend.codebase.buildgraph.project_file_explorer.project_files_iterator import ProjectFilesIterator
from backend.codebase.buildgraph.project_graph_creator import ProjectGraphCreator


class TestGraphBuilder(unittest.TestCase):
    def setUp(self):
        self.root_path = "/path/to/project"
        self.extensions_to_skip = [".md", ".txt"]
        self.names_to_skip = ["venv", "__pycache__"]
        self.graph_environment = MagicMock(spec=GraphEnvironment)

    @patch("backend.codebase.buildgraph.graphbuild.graph_builder.ProjectGraphCreator")
    @patch("backend.codebase.buildgraph.graphbuild.graph_builder.ProjectFilesIterator")
    @patch("backend.codebase.buildgraph.graphbuild.graph_builder.LspQueryHelper")
    def test_build_with_hierarchy_only(self, mock_lsp_helper, mock_files_iterator, mock_graph_creator):
        # Mock LspQueryHelper
        mock_lsp_instance = MagicMock()
        mock_lsp_helper.return_value = mock_lsp_instance

        # Mock ProjectFilesIterator
        mock_files_iterator_instance = MagicMock()
        mock_files_iterator.return_value = mock_files_iterator_instance

        # Mock ProjectGraphCreator
        mock_graph_creator_instance = MagicMock()
        mock_graph_creator.return_value = mock_graph_creator_instance
        mock_graph = MagicMock(spec=Graph)
        mock_graph_creator_instance.build_hierarchy_only.return_value = mock_graph

        # Initialize GraphBuilder with only_hierarchy=True
        builder = GraphBuilder(
            root_path=self.root_path,
            extensions_to_skip=self.extensions_to_skip,
            names_to_skip=self.names_to_skip,
            only_hierarchy=True,
            graph_environment=self.graph_environment,
        )

        # Call the build method
        result = builder.build()

        # Assertions
        mock_lsp_helper.assert_called_once_with(root_uri=self.root_path)
        mock_lsp_instance.start.assert_called_once()
        mock_files_iterator.assert_called_once_with(
            root_path=self.root_path,
            extensions_to_skip=self.extensions_to_skip,
            names_to_skip=self.names_to_skip,
        )
        mock_graph_creator.assert_called_once_with(
            self.root_path,
            mock_lsp_instance,
            mock_files_iterator_instance,
            graph_environment=self.graph_environment,
        )
        mock_graph_creator_instance.build_hierarchy_only.assert_called_once()
        mock_lsp_instance.shutdown_exit_close.assert_called_once()
        self.assertEqual(result, mock_graph)

    @patch("backend.codebase.buildgraph.graphbuild.graph_builder.ProjectGraphCreator")
    @patch("backend.codebase.buildgraph.graphbuild.graph_builder.ProjectFilesIterator")
    @patch("backend.codebase.buildgraph.graphbuild.graph_builder.LspQueryHelper")
    def test_build_with_full_graph(self, mock_lsp_helper, mock_files_iterator, mock_graph_creator):
        # Mock LspQueryHelper
        mock_lsp_instance = MagicMock()
        mock_lsp_helper.return_value = mock_lsp_instance

        # Mock ProjectFilesIterator
        mock_files_iterator_instance = MagicMock()
        mock_files_iterator.return_value = mock_files_iterator_instance

        # Mock ProjectGraphCreator
        mock_graph_creator_instance = MagicMock()
        mock_graph_creator.return_value = mock_graph_creator_instance
        mock_graph = MagicMock(spec=Graph)
        mock_graph_creator_instance.build.return_value = mock_graph

        # Initialize GraphBuilder with only_hierarchy=False
        builder = GraphBuilder(
            root_path=self.root_path,
            extensions_to_skip=self.extensions_to_skip,
            names_to_skip=self.names_to_skip,
            only_hierarchy=False,
            graph_environment=self.graph_environment,
        )

        # Call the build method
        result = builder.build()

        # Assertions
        mock_lsp_helper.assert_called_once_with(root_uri=self.root_path)
        mock_lsp_instance.start.assert_called_once()
        mock_files_iterator.assert_called_once_with(
            root_path=self.root_path,
            extensions_to_skip=self.extensions_to_skip,
            names_to_skip=self.names_to_skip,
        )
        mock_graph_creator.assert_called_once_with(
            self.root_path,
            mock_lsp_instance,
            mock_files_iterator_instance,
            graph_environment=self.graph_environment,
        )
        mock_graph_creator_instance.build.assert_called_once()
        mock_lsp_instance.shutdown_exit_close.assert_called_once()
        self.assertEqual(result, mock_graph)

    @patch("backend.codebase.buildgraph.graphbuild.graph_builder.ProjectFilesIterator")
    def test_get_project_files_iterator(self, mock_files_iterator):
        # Mock ProjectFilesIterator
        mock_files_iterator_instance = MagicMock()
        mock_files_iterator.return_value = mock_files_iterator_instance

        # Initialize GraphBuilder
        builder = GraphBuilder(
            root_path=self.root_path,
            extensions_to_skip=self.extensions_to_skip,
            names_to_skip=self.names_to_skip,
            graph_environment=self.graph_environment,
        )

        # Call the _get_project_files_iterator method
        result = builder._get_project_files_iterator()

        # Assertions
        mock_files_iterator.assert_called_once_with(
            root_path=self.root_path,
            extensions_to_skip=self.extensions_to_skip,
            names_to_skip=self.names_to_skip,
        )
        self.assertEqual(result, mock_files_iterator_instance)

    @patch("backend.codebase.buildgraph.graphbuild.graph_builder.LspQueryHelper")
    def test_get_started_lsp_query_helper(self, mock_lsp_helper):
        # Mock LspQueryHelper
        mock_lsp_instance = MagicMock()
        mock_lsp_helper.return_value = mock_lsp_instance

        # Initialize GraphBuilder
        builder = GraphBuilder(
            root_path=self.root_path,
            graph_environment=self.graph_environment,
        )

        # Call the _get_started_lsp_query_helper method
        result = builder._get_started_lsp_query_helper()

        # Assertions
        mock_lsp_helper.assert_called_once_with(root_uri=self.root_path)
        mock_lsp_instance.start.assert_called_once()
        self.assertEqual(result, mock_lsp_instance)


if __name__ == "__main__":
    unittest.main()

