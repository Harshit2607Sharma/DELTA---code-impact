import unittest
from unittest.mock import MagicMock, patch
import sys
import os

# Add parent directories to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../../backend')))
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../../backend/codebase')))

# Import required modules
from backend.codebase.buildgraph.code_hierarchy.languages.python_definitions import PythonDefinitions
from backend.codebase.buildgraph.code_hierarchy.languages.FoundRelationshipScope import FoundRelationshipScope
from backend.codebase.buildgraph.graph.node.types.node_labels import NodeLabels
from backend.codebase.buildgraph.graph.relationship.relationship_type import RelationshipType
from backend.codebase.buildgraph.graph.node import Node as GraphNode
from tree_sitter import Node, Parser


class TestPythonDefinitions(unittest.TestCase):
    """Test suite for PythonDefinitions class."""
    
    def setUp(self):
        """Set up test fixtures."""
        # Create mock nodes
        self.mock_class_node = MagicMock(spec=Node)
        self.mock_class_node.type = "class_definition"
        
        self.mock_function_node = MagicMock(spec=Node)
        self.mock_function_node.type = "function_definition"
        
        self.mock_import_node = MagicMock(spec=Node)
        self.mock_import_node.type = "import_from_statement"
        
        self.mock_call_node = MagicMock(spec=Node)
        self.mock_call_node.type = "call"
        
        # Create mock child nodes
        self.mock_name_node = MagicMock(spec=Node)
        self.mock_name_node.type = "identifier"
        self.mock_name_node.text = b"TestClass"
        
        self.mock_body_node = MagicMock(spec=Node)
        self.mock_body_node.type = "block"
        
        # Setup node relationships
        self.mock_class_node.child_by_field_name = lambda name: self.mock_name_node if name == "name" else self.mock_body_node if name == "body" else None
        self.mock_function_node.child_by_field_name = lambda name: self.mock_name_node if name == "name" else self.mock_body_node if name == "body" else None
        
        # Create mock graph node
        self.mock_graph_node = MagicMock(spec=GraphNode)
        self.mock_graph_node.label = NodeLabels.CLASS

    def test_get_language_name(self):
        """Test that get_language_name returns 'python'."""
        self.assertEqual(PythonDefinitions.get_language_name(), "python")

    def test_get_parsers_for_extensions(self):
        """Test that get_parsers_for_extensions returns dict with .py parser."""
        parsers = PythonDefinitions.get_parsers_for_extensions()
        self.assertIn(".py", parsers)
        self.assertIsInstance(parsers[".py"], Parser)

    def test_should_create_node(self):
        """Test that should_create_node returns True for class and function nodes."""
        # Test with class node
        self.assertTrue(PythonDefinitions.should_create_node(self.mock_class_node))
        
        # Test with function node
        self.assertTrue(PythonDefinitions.should_create_node(self.mock_function_node))
        
        # Test with import node (should be False)
        self.assertFalse(PythonDefinitions.should_create_node(self.mock_import_node))

    def test_get_identifier_node(self):
        """Test that get_identifier_node returns the name node."""
        identifier_node = PythonDefinitions.get_identifier_node(self.mock_class_node)
        self.assertEqual(identifier_node, self.mock_name_node)

    def test_get_body_node(self):
        """Test that get_body_node returns the body node."""
        body_node = PythonDefinitions.get_body_node(self.mock_class_node)
        self.assertEqual(body_node, self.mock_body_node)

    @patch('backend.codebase.buildgraph.code_hierarchy.languages.python_definitions.PythonDefinitions._find_relationship_type')
    def test_get_relationship_type(self, mock_find_relationship):
        """Test that get_relationship_type calls _find_relationship_type with correct args."""
        mock_found_scope = FoundRelationshipScope(self.mock_call_node, RelationshipType.CALLS)
        mock_find_relationship.return_value = mock_found_scope
        
        result = PythonDefinitions.get_relationship_type(self.mock_graph_node, self.mock_call_node)
        
        # Verify that _find_relationship_type was called correctly
        mock_find_relationship.assert_called_once_with(
            node_label=self.mock_graph_node.label,
            node_in_point_reference=self.mock_call_node
        )
        
        # Verify result
        self.assertEqual(result, mock_found_scope)

    def test_get_node_label_from_type(self):
        """Test that get_node_label_from_type returns the correct NodeLabels."""
        # Test class definition
        class_label = PythonDefinitions.get_node_label_from_type("class_definition")
        self.assertEqual(str(class_label), str(NodeLabels.CLASS))
        
        # Test function definition
        function_label = PythonDefinitions.get_node_label_from_type("function_definition")
        self.assertEqual(str(function_label), str(NodeLabels.FUNCTION))
        
        # Test unknown type (should raise KeyError)
        with self.assertRaises(KeyError):
            PythonDefinitions.get_node_label_from_type("unknown_type")

    def test_get_language_file_extensions(self):
        """Test that get_language_file_extensions returns {'.py'}."""
        extensions = PythonDefinitions.get_language_file_extensions()
        self.assertEqual(extensions, {".py"})

    @patch('backend.codebase.buildgraph.code_hierarchy.languages.python_definitions.PythonDefinitions._get_relationship_types_by_label')
    @patch('backend.codebase.buildgraph.code_hierarchy.languages.language_definitions.LanguageDefinitions._traverse_and_find_relationships')
    def test_find_relationship_type(self, mock_traverse, mock_get_types):
        """Test that _find_relationship_type calls the correct methods."""
        # Setup mock return values
        class_relationships = {
            "import_from_statement": RelationshipType.IMPORTS,
            "call": RelationshipType.INSTANTIATES
        }
        mock_get_types.return_value = {NodeLabels.CLASS: class_relationships}
        
        mock_found_scope = FoundRelationshipScope(self.mock_import_node, RelationshipType.IMPORTS)
        mock_traverse.return_value = mock_found_scope
        
        # Call the method
        result = PythonDefinitions._find_relationship_type(NodeLabels.CLASS, self.mock_import_node)
        
        # Verify that _get_relationship_types_by_label was called
        mock_get_types.assert_called_once()
        
        # Verify that _traverse_and_find_relationships was called correctly
        mock_traverse.assert_called_once_with(self.mock_import_node, class_relationships)
        
        # Verify result
        self.assertEqual(result, mock_found_scope)

    def test_get_relationship_types_by_label(self):
        """Test that _get_relationship_types_by_label returns the correct dictionary."""
        result = PythonDefinitions._get_relationship_types_by_label()
        
        # Convert NodeLabels enum keys to strings for comparison
        result_keys_str = [str(key) for key in result.keys()]
        
        # Check that expected keys exist
        self.assertIn(str(NodeLabels.CLASS), result_keys_str)
        self.assertIn(str(NodeLabels.FUNCTION), result_keys_str)
        
        # Get the class relationships dict
        class_dict = None
        for key, value in result.items():
            if str(key) == str(NodeLabels.CLASS):
                class_dict = value
                break
        
        # Verify some relationships
        self.assertIsNotNone(class_dict)
        self.assertIn("import_from_statement", class_dict)
        # Compare as strings instead of direct enum comparison
        self.assertEqual(str(class_dict["import_from_statement"]), str(RelationshipType.IMPORTS))


if __name__ == '__main__':
    unittest.main()