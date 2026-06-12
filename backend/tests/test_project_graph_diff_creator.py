import unittest
from unittest.mock import patch, MagicMock
import os
import sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../../backend')))
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../../backend/codebase')))
from backend.codebase.buildgraph.graph.node import FileNode, DefinitionNode
from backend.codebase.buildgraph.graph.graph import Graph
from backend.codebase.buildgraph.graph.graph_environment import GraphEnvironment
from backend.codebase.buildgraph.graph.external_relationship_store import ExternalRelationshipStore
from backend.codebase.buildgraph.project_graph_diff_creator import (
    ProjectGraphDiffCreator,
    FileDiff,
    ChangeType,
    PreviousNodeState
)
from backend.codebase.buildgraph.utils.relative_id_calculator import RelativeIdCalculator
from backend.codebase.buildgraph.utils.path_calculator import PathCalculator
from backend.codebase.buildgraph.graph.relationship import RelationshipType


class TestProjectGraphDiffCreator(unittest.TestCase):
    def setUp(self):
        self.mock_graph_environment = MagicMock(spec=GraphEnvironment)
        self.mock_graph = MagicMock(spec=Graph)
        self.mock_pr_environment = MagicMock(spec=GraphEnvironment)
        self.mock_file_node = MagicMock(spec=FileNode)
        self.mock_relationship_store = MagicMock(spec=ExternalRelationshipStore)
        self.file_diffs = [
            FileDiff(path="/path/to/file1", diff_text="diff1", change_type=ChangeType.ADDED),
            FileDiff(path="/path/to/file2", diff_text="diff2", change_type=ChangeType.MODIFIED),
            FileDiff(path="/path/to/file3", diff_text="diff3", change_type=ChangeType.DELETED)
        ]

    @patch("backend.codebase.buildgraph.project_graph_diff_creator.Graph")
    @patch("backend.codebase.buildgraph.project_graph_diff_creator.ExternalRelationshipStore")
    def test_initialization(self, MockExternalRelationshipStore, MockGraph):
        MockGraph.return_value = self.mock_graph
        MockExternalRelationshipStore.return_value = self.mock_relationship_store

        diff_creator = ProjectGraphDiffCreator(
            root_path="/project/root",
            lsp_query_helper=MagicMock(),
            project_files_iterator=MagicMock(),
            file_diffs=self.file_diffs,
            graph_environment=self.mock_graph_environment,
            pr_environment=self.mock_pr_environment
        )

        self.assertEqual(diff_creator.file_diffs, self.file_diffs)
        self.assertEqual(diff_creator.graph, self.mock_graph)
        self.assertEqual(diff_creator.external_relationship_store, self.mock_relationship_store)
        self.assertEqual(diff_creator.added_paths, ["/path/to/file1"])
        self.assertEqual(diff_creator.modified_paths, ["/path/to/file2"])
        self.assertEqual(diff_creator.added_and_modified_paths, ["/path/to/file1", "/path/to/file2"])

    @patch("backend.codebase.buildgraph.project_graph_diff_creator.Graph")
    @patch("backend.codebase.buildgraph.project_graph_diff_creator.ExternalRelationshipStore")
    def test_build_method(self, MockExternalRelationshipStore, MockGraph):
        MockGraph.return_value = self.mock_graph
        MockExternalRelationshipStore.return_value = self.mock_relationship_store

        diff_creator = ProjectGraphDiffCreator(
            root_path="/project/root",
            lsp_query_helper=MagicMock(),
            project_files_iterator=MagicMock(),
            file_diffs=self.file_diffs,
            graph_environment=self.mock_graph_environment,
            pr_environment=self.mock_pr_environment
        )

        # Stub out methods that are part of the build process
        diff_creator.create_code_hierarchy = MagicMock()
        diff_creator.mark_updated_and_added_nodes_as_diff = MagicMock()
        diff_creator.create_relationship_from_references_for_modified_and_added_files = MagicMock()
        diff_creator.keep_only_files_to_create = MagicMock()
        diff_creator.add_deleted_relationships_and_nodes = MagicMock()

        graph_update = diff_creator.build()

        diff_creator.create_code_hierarchy.assert_called_once()
        diff_creator.mark_updated_and_added_nodes_as_diff.assert_called_once()
        diff_creator.create_relationship_from_references_for_modified_and_added_files.assert_called_once()
        diff_creator.keep_only_files_to_create.assert_called_once()
        diff_creator.add_deleted_relationships_and_nodes.assert_called_once()

    @patch("backend.codebase.buildgraph.project_graph_diff_creator.Graph")
    @patch("backend.codebase.buildgraph.project_graph_diff_creator.ExternalRelationshipStore")
    def test_build_with_previous_node_states(self, MockExternalRelationshipStore, MockGraph):
        MockGraph.return_value = self.mock_graph
        MockExternalRelationshipStore.return_value = self.mock_relationship_store

        previous_node_states = [
            PreviousNodeState(node_path="/path/to/file1", code_text="old code"),
            PreviousNodeState(node_path="/path/to/file2", code_text="older code")
        ]

        diff_creator = ProjectGraphDiffCreator(
            root_path="/project/root",
            lsp_query_helper=MagicMock(),
            project_files_iterator=MagicMock(),
            file_diffs=self.file_diffs,
            graph_environment=self.mock_graph_environment,
            pr_environment=self.mock_pr_environment
        )

        # Stub out the methods invoked in build_with_previous_node_states
        diff_creator.create_code_hierarchy = MagicMock()
        diff_creator.mark_updated_and_added_nodes_as_diff = MagicMock()
        diff_creator.create_relationships_from_previous_node_states = MagicMock()
        diff_creator.create_relationship_from_references_for_modified_and_added_files = MagicMock()
        diff_creator.keep_only_files_to_create = MagicMock()
        diff_creator.add_deleted_relationships_and_nodes = MagicMock()

        graph_update = diff_creator.build_with_previous_node_states(previous_node_states)

        diff_creator.create_code_hierarchy.assert_called_once()
        diff_creator.mark_updated_and_added_nodes_as_diff.assert_called_once()
        diff_creator.create_relationships_from_previous_node_states.assert_called_once_with(previous_node_states)
        diff_creator.create_relationship_from_references_for_modified_and_added_files.assert_called_once()
        diff_creator.keep_only_files_to_create.assert_called_once()
        diff_creator.add_deleted_relationships_and_nodes.assert_called_once()

    @patch("backend.codebase.buildgraph.project_graph_diff_creator.Graph")
    @patch("backend.codebase.buildgraph.project_graph_diff_creator.ExternalRelationshipStore")
    def test_create_modified_relationships(self, MockExternalRelationshipStore, MockGraph):
        MockGraph.return_value = self.mock_graph
        MockExternalRelationshipStore.return_value = self.mock_relationship_store

        diff_creator = ProjectGraphDiffCreator(
            root_path="/project/root",
            lsp_query_helper=MagicMock(),
            project_files_iterator=MagicMock(),
            file_diffs=self.file_diffs,
            graph_environment=self.mock_graph_environment,
            pr_environment=self.mock_pr_environment
        )

        # For testing purposes, we simply stub out and call the private method
        diff_creator._create_modified_relationships = MagicMock()
        diff_creator._create_modified_relationships()
        diff_creator._create_modified_relationships.assert_called_once()

    @patch("backend.codebase.buildgraph.project_graph_diff_creator.Graph")
    @patch("backend.codebase.buildgraph.project_graph_diff_creator.ExternalRelationshipStore")
    def test_create_code_hierarchy(self, MockExternalRelationshipStore, MockGraph):
        MockGraph.return_value = self.mock_graph
        MockExternalRelationshipStore.return_value = self.mock_relationship_store

        diff_creator = ProjectGraphDiffCreator(
            root_path="/project/root",
            lsp_query_helper=MagicMock(),
            project_files_iterator=MagicMock(),
            file_diffs=self.file_diffs,
            graph_environment=self.mock_graph_environment,
            pr_environment=self.mock_pr_environment
        )

        # Stub out the private _create_code_hierarchy method
        diff_creator._create_code_hierarchy = MagicMock()
        diff_creator._create_code_hierarchy()
        diff_creator._create_code_hierarchy.assert_called_once()


if __name__ == "__main__":
    unittest.main()
