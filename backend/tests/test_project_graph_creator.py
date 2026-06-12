import unittest
from unittest.mock import MagicMock, patch
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../../backend')))
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../../backend/codebase')))
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../../backend/codebase/buildgraph')))

# Use the same import path as the implementation code
from buildgraph.code_references import LspQueryHelper, FileExtensionNotSupported
from buildgraph.project_file_explorer import ProjectFilesIterator, File, Folder
from buildgraph.graph.graph import Graph
from buildgraph.graph.node import NodeLabels, NodeFactory
from buildgraph.graph.relationship import RelationshipCreator
from buildgraph.code_hierarchy import TreeSitterHelper
from buildgraph.code_hierarchy.languages.python_definitions import PythonDefinitions
from buildgraph.project_graph_creator import ProjectGraphCreator


class TestProjectGraphCreator(unittest.TestCase):
    
    def setUp(self):
        self.mock_lsp_helper = MagicMock(spec=LspQueryHelper)
        self.mock_project_iterator = MagicMock(spec=ProjectFilesIterator)
        self.graph_creator = ProjectGraphCreator("/test/path", self.mock_lsp_helper, self.mock_project_iterator)
    
    def test_initialization(self):
        self.assertEqual(self.graph_creator.root_path, "/test/path")
        # Use isinstance for comparing types to avoid import path issues
        self.assertTrue(isinstance(self.graph_creator.graph, Graph))

    @patch("time.sleep", return_value=None)  # Avoid actual sleep
    def test_build(self, _):
        self.graph_creator.create_code_hierarchy = MagicMock()
        self.graph_creator.create_relationships_from_references_for_files = MagicMock()
        
        graph = self.graph_creator.build()
        
        self.graph_creator.create_code_hierarchy.assert_called_once()
        self.graph_creator.create_relationships_from_references_for_files.assert_called_once()
        # Use isinstance for comparing types
        self.assertTrue(isinstance(graph, Graph))

    def test_build_hierarchy_only(self):
        self.graph_creator.create_code_hierarchy = MagicMock()
        graph = self.graph_creator.build_hierarchy_only()
        
        self.graph_creator.create_code_hierarchy.assert_called_once()
        # Use isinstance for comparing types
        self.assertTrue(isinstance(graph, Graph))
    
    def test_create_code_hierarchy(self):
        # Set up the iterator to return something
        mock_folder = MagicMock(spec=Folder)
        self.mock_project_iterator.__iter__.return_value = [mock_folder]
        
        # Replace the process_folder method with a mock
        self.graph_creator.process_folder = MagicMock()
        
        # Call the method
        self.graph_creator.create_code_hierarchy()
        
        # Verify process_folder was called with the folder
        self.graph_creator.process_folder.assert_called_once_with(mock_folder)

    def test_process_folder(self):
        # Set up the mock folder with required attributes
        mock_folder = MagicMock(spec=Folder)
        mock_folder.files = [MagicMock(spec=File)]
        mock_folder.folders = []
        mock_folder_node = MagicMock()
        
        self.graph_creator.add_or_get_folder_node = MagicMock(return_value=mock_folder_node)
        self.graph_creator.create_subfolder_nodes = MagicMock(return_value=[])
        self.graph_creator.process_files = MagicMock()
        
        self.graph_creator.process_folder(mock_folder)
        self.graph_creator.add_or_get_folder_node.assert_called_once_with(mock_folder)
        self.graph_creator.process_files.assert_called_once()

    def test_process_file(self):
        # Create mock file with required attributes
        mock_file = MagicMock(spec=File)
        mock_file.uri_path = "/test/file.py"
        mock_file.extension = ".py"
        
        mock_parent_folder = MagicMock()
        mock_parent_folder.relate_node_as_contain_relationship = MagicMock()
        
        mock_file_node = MagicMock()
        mock_file_node.label = NodeLabels.FILE
        mock_file_node.path = "/test/file.py"
        
        mock_tree_sitter = MagicMock()
        
        self.graph_creator._get_tree_sitter_for_file_extension = MagicMock(return_value=mock_tree_sitter)
        self.graph_creator.try_initialize_directory = MagicMock()
        self.graph_creator.create_file_nodes = MagicMock(return_value=[mock_file_node])
        self.graph_creator.graph.add_nodes = MagicMock()
        self.graph_creator.get_file_node_from_file_nodes = MagicMock(return_value=mock_file_node)
        
        self.graph_creator.process_file(mock_file, mock_parent_folder)
        self.graph_creator.graph.add_nodes.assert_called_once()
        mock_parent_folder.relate_node_as_contain_relationship.assert_called_once()

    def test_add_or_get_folder_node(self):
        # Create mock folder with required attributes
        mock_folder = MagicMock(spec=Folder)
        mock_folder.name = "test_folder"
        mock_folder.uri_path = "file:///test/folder"
        
        folder_node = MagicMock()
        NodeFactory.create_folder_node = MagicMock(return_value=folder_node)
        
        self.graph_creator.graph.has_folder_node_with_path = MagicMock(return_value=False)
        self.graph_creator.graph.add_node = MagicMock()
        
        result = self.graph_creator.add_or_get_folder_node(mock_folder)
        self.assertEqual(result, folder_node)
        self.graph_creator.graph.add_node.assert_called_once_with(folder_node)
    
    def test_create_subfolder_nodes(self):
        # Set up mock objects
        mock_folder = MagicMock(spec=Folder)
        mock_sub_folder = MagicMock(spec=Folder)
        mock_folder.folders = [mock_sub_folder]
        mock_folder_node = MagicMock()
        
        self.graph_creator.add_or_get_folder_node = MagicMock()
        self.graph_creator.create_subfolder_nodes(mock_folder, mock_folder_node)
        
        # Fix: Include the parent_folder argument in the assertion
        self.graph_creator.add_or_get_folder_node.assert_called_once_with(
            mock_sub_folder, parent_folder=mock_folder_node
        )

    def test_get_language_definition(self):
        # Use string comparison to avoid import path issues
        result = self.graph_creator._get_language_definition(".py")
        self.assertEqual(result.__name__, PythonDefinitions.__name__)
        self.assertEqual(result.__module__, PythonDefinitions.__module__)
        
        # Test non-Python extension
        other_result = self.graph_creator._get_language_definition(".xyz")
        self.assertNotEqual(other_result.__name__, PythonDefinitions.__name__)

    def test_create_relationships_from_references_for_files(self):
        mock_file_node = MagicMock()
        mock_file_node.label = NodeLabels.FILE
        
        self.graph_creator.graph.get_nodes_by_label = MagicMock(return_value=[mock_file_node])
        self.graph_creator.create_relationship_from_references = MagicMock()
        
        self.graph_creator.create_relationships_from_references_for_files()
        self.graph_creator.create_relationship_from_references.assert_called_once_with([mock_file_node])

    
if __name__ == "__main__":
    unittest.main()
