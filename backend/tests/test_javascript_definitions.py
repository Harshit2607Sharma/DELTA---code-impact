import unittest
from unittest.mock import MagicMock, patch
import sys
import os

# Add parent directories to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../../backend')))
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../../backend/codebase')))

# Import required modules
from backend.codebase.buildgraph.code_hierarchy.languages.javascript_definitions import JavascriptDefinitions
from backend.codebase.buildgraph.code_hierarchy.languages.FoundRelationshipScope import FoundRelationshipScope
from backend.codebase.buildgraph.graph.node.types.node_labels import NodeLabels
from backend.codebase.buildgraph.graph.relationship.relationship_type import RelationshipType
from backend.codebase.buildgraph.graph.node import Node as GraphNode
from tree_sitter import Node, Parser


class TestJavascriptDefinitions(unittest.TestCase):
    """Test suite for JavascriptDefinitions class."""
    
    def setUp(self):
        """Set up test fixtures."""
        # Create mock nodes
        self.mock_class_node = MagicMock(spec=Node)
        self.mock_class_node.type = "class_declaration"
        
        self.mock_function_node = MagicMock(spec=Node)
        self.mock_function_node.type = "function_declaration"
        
        self.mock_method_node = MagicMock(spec=Node)
        self.mock_method_node.type = "method_definition"
        
        self.mock_variable_node = MagicMock(spec=Node)
        self.mock_variable_node.type = "variable_declarator"
        
        self.mock_arrow_function = MagicMock(spec=Node)
        self.mock_arrow_function.type = "arrow_function"
        
        self.mock_call_expression = MagicMock(spec=Node)
        self.mock_call_expression.type = "call_expression"
        self.mock_call_expression.parent = None
        
        # Create mock child nodes
        self.mock_name_node = MagicMock(spec=Node)
        self.mock_name_node.type = "identifier"
        self.mock_name_node.text = b"TestClass"
        
        self.mock_body_node = MagicMock(spec=Node)
        self.mock_body_node.type = "block"
        
        # Setup node relationships
        def class_child_by_field(name):
            return self.mock_name_node if name == "name" else self.mock_body_node if name == "body" else None
            
        self.mock_class_node.child_by_field_name = class_child_by_field
        self.mock_function_node.child_by_field_name = class_child_by_field
        
        # Setup arrow function node
        def var_child_by_field(name):
            return self.mock_arrow_function if name == "value" else None
            
        def arrow_child_by_field(name):
            return self.mock_body_node if name == "body" else None
            
        self.mock_variable_node.child_by_field_name = var_child_by_field
        self.mock_arrow_function.child_by_field_name = arrow_child_by_field
        
        # Create mock graph node
        self.mock_graph_node = MagicMock(spec=GraphNode)
        self.mock_graph_node.label = NodeLabels.CLASS

    def test_get_language_name(self):
        """Test that get_language_name returns 'javascript'."""
        self.assertEqual(JavascriptDefinitions.get_language_name(), "javascript")

    def test_get_parsers_for_extensions(self):
        """Test that get_parsers_for_extensions returns dict with .js and .jsx parsers."""
        parsers = JavascriptDefinitions.get_parsers_for_extensions()
        self.assertIn(".js", parsers)
        self.assertIn(".jsx", parsers)
        self.assertIsInstance(parsers[".js"], Parser)
        self.assertIsInstance(parsers[".jsx"], Parser)

    def test_should_create_node_class(self):
        """Test should_create_node with class_declaration."""
        self.assertTrue(JavascriptDefinitions.should_create_node(self.mock_class_node))
        
    def test_should_create_node_function(self):
        """Test should_create_node with function_declaration."""
        self.assertTrue(JavascriptDefinitions.should_create_node(self.mock_function_node))
        
    def test_should_create_node_arrow_function(self):
        """Test should_create_node with variable_declarator that has an arrow_function."""
        self.assertTrue(JavascriptDefinitions.should_create_node(self.mock_variable_node))
        
    def test_should_not_create_node(self):
        """Test should_create_node with non-creatable node."""
        mock_other = MagicMock(spec=Node)
        mock_other.type = "expression_statement"
        mock_other.child_by_field_name = lambda _: None
        self.assertFalse(JavascriptDefinitions.should_create_node(mock_other))

    def test_get_identifier_node(self):
        """Test that get_identifier_node returns the name node."""
        identifier_node = JavascriptDefinitions.get_identifier_node(self.mock_class_node)
        self.assertEqual(identifier_node, self.mock_name_node)

    def test_get_body_node_normal(self):
        """Test that get_body_node returns the body node for normal nodes."""
        body_node = JavascriptDefinitions.get_body_node(self.mock_class_node)
        self.assertEqual(body_node, self.mock_body_node)
        
    def test_get_body_node_arrow_function(self):
        """Test that get_body_node returns the arrow function's body."""
        body_node = JavascriptDefinitions.get_body_node(self.mock_variable_node)
        self.assertEqual(body_node, self.mock_body_node)

    def test_get_language_file_extensions(self):
        """Test that get_language_file_extensions returns {'.js', '.jsx'}."""
        extensions = JavascriptDefinitions.get_language_file_extensions()
        self.assertEqual(extensions, {".js", ".jsx"})

    @patch('backend.codebase.buildgraph.code_hierarchy.languages.javascript_definitions.JavascriptDefinitions._find_relationship_type')
    def test_get_relationship_type(self, mock_find_relationship):
        """Test get_relationship_type method."""
        expected_result = FoundRelationshipScope(self.mock_call_expression, RelationshipType.CALLS)
        mock_find_relationship.return_value = expected_result
        
        result = JavascriptDefinitions.get_relationship_type(self.mock_graph_node, self.mock_call_expression)
        
        # Assert _find_relationship_type was called correctly
        mock_find_relationship.assert_called_once_with(
            node_label=self.mock_graph_node.label,
            node_in_point_reference=self.mock_call_expression
        )
        
        # Assert result matches expected
        self.assertEqual(result, expected_result)

    @patch('backend.codebase.buildgraph.code_hierarchy.languages.javascript_definitions.JavascriptDefinitions._get_relationship_types_by_label')
    @patch('backend.codebase.buildgraph.code_hierarchy.languages.language_definitions.LanguageDefinitions._traverse_and_find_relationships')
    def test_find_relationship_type(self, mock_traverse, mock_get_types):
        """Test _find_relationship_type method."""
        # Setup mock data
        rel_types = {
            NodeLabels.CLASS: {
                "call_expression": RelationshipType.INSTANTIATES
            }
        }
        mock_get_types.return_value = rel_types
        
        expected_result = FoundRelationshipScope(self.mock_call_expression, RelationshipType.INSTANTIATES)
        mock_traverse.return_value = expected_result
        
        # Call the method
        result = JavascriptDefinitions._find_relationship_type(NodeLabels.CLASS, self.mock_call_expression)
        
        # Assert _get_relationship_types_by_label was called
        mock_get_types.assert_called_once()
        
        # Assert _traverse_and_find_relationships was called with correct args
        mock_traverse.assert_called_once_with(self.mock_call_expression, rel_types.get(NodeLabels.CLASS, {}))
        
        # Assert result matches expected
        self.assertEqual(result, expected_result)

    def test_get_relationship_types_by_label(self):
        """Test that _get_relationship_types_by_label returns the correct dictionary."""
        result = JavascriptDefinitions._get_relationship_types_by_label()
        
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
        self.assertIn("import_specifier", class_dict)
        self.assertEqual(str(class_dict["import_specifier"]), str(RelationshipType.IMPORTS))

    def test_traverse_and_find_relationships_fixed(self):
        """Test _traverse_and_find_relationships with an explicit depth limit to avoid infinite loops."""
        # Prepare mock nodes with parent chain
        parent_node = MagicMock(spec=Node)
        parent_node.type = "import_specifier"
        parent_node.parent = None
        
        child_node = MagicMock(spec=Node)
        child_node.type = "identifier"
        child_node.parent = parent_node
        
        grandchild = MagicMock(spec=Node)
        grandchild.type = "string"
        grandchild.parent = child_node
        
        # Create relationship mapping
        relationships = {
            "import_specifier": RelationshipType.IMPORTS
        }
        
        # Call the method starting from grandchild
        result = JavascriptDefinitions._traverse_and_find_relationships(grandchild, relationships)
        
        # Assert we got the right relationship type
        self.assertEqual(str(result), str(RelationshipType.IMPORTS))

    def test_traverse_and_find_relationships_no_match(self):
        """Test _traverse_and_find_relationships when no match is found."""
        # Create node with no matching parent types
        node = MagicMock(spec=Node)
        node.type = "string"
        node.parent = None
        
        # Relationship map with no matching entries
        relationships = {
            "import_specifier": RelationshipType.IMPORTS
        }
        
        # Call the method
        result = JavascriptDefinitions._traverse_and_find_relationships(node, relationships)
        
        # Assert no relationship was found
        self.assertIsNone(result)

    def test_get_relationship_type_for_node(self):
        """Test _get_relationship_type_for_node method."""
        # Create test node
        node = MagicMock(spec=Node)
        node.type = "call_expression"
        
        # Create relationship mapping
        relationships = {
            "call_expression": RelationshipType.CALLS
        }
        
        # Call the method
        result = JavascriptDefinitions._get_relationship_type_for_node(node, relationships)
        
        # Assert result is the expected RelationshipType
        self.assertEqual(str(result), str(RelationshipType.CALLS))

    def test_get_relationship_type_for_node_no_match(self):
        """Test _get_relationship_type_for_node when no match is found."""
        # Create node with type not in mapping
        node = MagicMock(spec=Node)
        node.type = "string"
        
        # Relationship map with no matching entries
        relationships = {
            "call_expression": RelationshipType.CALLS
        }
        
        # Call the method
        result = JavascriptDefinitions._get_relationship_type_for_node(node, relationships)
        
        # Assert no relationship was found
        self.assertIsNone(result)

    def test_get_relationship_type_for_node_none(self):
        """Test _get_relationship_type_for_node with None node."""
        # Call with None node
        result = JavascriptDefinitions._get_relationship_type_for_node(None, {})
        
        # Assert result is None
        self.assertIsNone(result)

    def test_get_node_label_from_type(self):
        """Test get_node_label_from_type method."""
        # Test class declaration
        class_label = JavascriptDefinitions.get_node_label_from_type("class_declaration")
        self.assertEqual(str(class_label), str(NodeLabels.CLASS))
        
        # Test function declaration
        function_label = JavascriptDefinitions.get_node_label_from_type("function_declaration")
        self.assertEqual(str(function_label), str(NodeLabels.FUNCTION))
        
        # Test method definition
        method_label = JavascriptDefinitions.get_node_label_from_type("method_definition")
        self.assertEqual(str(method_label), str(NodeLabels.FUNCTION))
        
        # Test interface declaration
        interface_label = JavascriptDefinitions.get_node_label_from_type("interface_declaration")
        self.assertEqual(str(interface_label), str(NodeLabels.CLASS))
        
        # Test variable_declarator (arrow function)
        var_label = JavascriptDefinitions.get_node_label_from_type("variable_declarator")
        self.assertEqual(str(var_label), str(NodeLabels.FUNCTION))

    def test_get_node_label_from_type_unknown(self):
        """Test get_node_label_from_type with unknown type."""
        # Test with unknown type (should raise KeyError)
        with self.assertRaises(KeyError):
            JavascriptDefinitions.get_node_label_from_type("unknown_type")
            
    


if __name__ == '__main__':
    unittest.main()