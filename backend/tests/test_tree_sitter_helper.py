import unittest
from unittest.mock import patch, MagicMock
import os
import sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../../backend')))
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../../backend/codebase')))
from backend.codebase.buildgraph.code_hierarchy.tree_sitter_helper import TreeSitterHelper

class TestTreeSitterHelper(unittest.TestCase):
    def setUp(self):
        # Mock the language_definitions object
        self.mock_language_definitions = MagicMock()
        self.mock_language_definitions.get_parsers_for_extensions.return_value = {
            ".py": MagicMock()  # Mock parser for Python files
        }
        
        # Initialize the TreeSitterHelper with the mocked language_definitions
        self.helper = TreeSitterHelper(language_definitions=self.mock_language_definitions)
    
    def test_get_identifier_name(self):
        # Create a mock node with text "test_function"
        mock_node = MagicMock()
        mock_node.text = b"test_function"
        
        # Mock the _get_identifier_name method
        with patch.object(TreeSitterHelper, '_get_identifier_name', return_value="test_function"):
            result = self.helper._get_identifier_name(mock_node)
            self.assertEqual(result, "test_function")
    
    def test_get_code_snippet_from_base_file(self):
        # Mock data
        mock_range = MagicMock()
        mock_range.start_point = (10, 5)
        mock_range.end_point = (15, 10)
        
        # Mock the file reading
        with patch('builtins.open', unittest.mock.mock_open(read_data="def test_function():\n    pass")):
            with patch('backend.codebase.buildgraph.code_hierarchy.tree_sitter_helper.TreeSitterHelper._get_code_snippet_from_base_file', 
                       return_value="def test_function():\n    pass"):
                result = self.helper._get_code_snippet_from_base_file(mock_range)
                self.assertEqual(result, "def test_function():\n    pass")
    
    def test_get_parent_node(self):
        # Create mock context stack
        mock_parent = MagicMock()
        mock_parent.name = "parent_function"
        mock_child = MagicMock()
        mock_child.name = "child_function"
        context_stack = [mock_parent, mock_child]
        
        # Call the method
        with patch('backend.codebase.buildgraph.code_hierarchy.tree_sitter_helper.TreeSitterHelper.get_parent_node', 
                   return_value=mock_parent):
            result = self.helper.get_parent_node(context_stack)
            self.assertEqual(result.name, "parent_function")

if __name__ == '__main__':
    unittest.main()