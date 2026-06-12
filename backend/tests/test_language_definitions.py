import unittest
from unittest.mock import MagicMock, patch
import sys
import os
from typing import Dict, Optional, Set

# Add the parent directory to sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../')))

# Import the module to test
from codebase.buildgraph.code_hierarchy.languages.language_definitions import (
    LanguageDefinitions,
    BodyNodeNotFound,
    IdentifierNodeNotFound
)
from codebase.buildgraph.code_hierarchy.languages.FoundRelationshipScope import FoundRelationshipScope
from codebase.buildgraph.graph.node import NodeLabels
from codebase.buildgraph.graph.relationship import RelationshipType
from tree_sitter import Parser, Node


# Mock implementation of LanguageDefinitions for testing
class MockLanguageDefinition(LanguageDefinitions):
    @staticmethod
    def get_language_name() -> str:
        return "mock-language"

    @staticmethod
    def should_create_node(node: Node) -> bool:
        return LanguageDefinitions._should_create_node_base_implementation(node, ["function", "class", "method"])

    @staticmethod
    def get_identifier_node(node: Node) -> Node:
        return LanguageDefinitions._get_identifier_node_base_implementation(node)

    @staticmethod
    def get_body_node(node: Node) -> Node:
        return LanguageDefinitions._get_body_node_base_implementation(node)

    @staticmethod
    def get_relationship_type(node: Node, node_in_point_reference: Node) -> Optional[FoundRelationshipScope]:
        relationships = {
            "call": RelationshipType.CALLS,
            "import": RelationshipType.IMPORTS,
            "extends": RelationshipType.EXTENDS,
        }
        return LanguageDefinitions._traverse_and_find_relationships(node_in_point_reference, relationships)

    @staticmethod
    def get_node_label_from_type(type: str) -> NodeLabels:
        mapping = {
            "function": NodeLabels.FUNCTION,
            "class": NodeLabels.CLASS,
            "method": NodeLabels.METHOD,
        }
        return mapping.get(type, NodeLabels.UNKNOWN)

    @staticmethod
    def get_language_file_extensions() -> Set[str]:
        return {".mock", ".test"}

    @staticmethod
    def get_parsers_for_extensions() -> Dict[str, Parser]:
        parser = Parser()
        return {".mock": parser, ".test": parser}


class TestLanguageDefinitions(unittest.TestCase):
    def setUp(self):
        # Create mock nodes for testing
        self.mock_node = MagicMock()
        self.mock_node.type = "function"
        self.mock_node.start_point = (1, 0)
        self.mock_node.end_point = (2, 0)
        self.mock_name_node = MagicMock()
        self.mock_body_node = MagicMock()
        
        # Configure child node fetching
        def child_by_field_name(name):
            if name == "name":
                return self.mock_name_node
            elif name == "body":
                return self.mock_body_node
            else:
                return None
        
        self.mock_node.child_by_field_name = child_by_field_name
        
        # Create instance of concrete implementation
        self.language_def = MockLanguageDefinition()

    def test_exception_classes(self):
        """Test the custom exception classes"""
        with self.assertRaises(BodyNodeNotFound):
            raise BodyNodeNotFound("Test message")
            
        with self.assertRaises(IdentifierNodeNotFound):
            raise IdentifierNodeNotFound("Test message")

    def test_get_language_name(self):
        """Test the get_language_name method"""
        self.assertEqual(self.language_def.get_language_name(), "mock-language")

    def test_should_create_node(self):
        """Test the should_create_node method"""
        # Node type in the allowed list
        self.mock_node.type = "function"
        self.assertTrue(self.language_def.should_create_node(self.mock_node))
        
        # Node type not in the allowed list
        self.mock_node.type = "variable"
        self.assertFalse(self.language_def.should_create_node(self.mock_node))

    def test_get_identifier_node(self):
        """Test the get_identifier_node method"""
        # Node with name field
        identifier = self.language_def.get_identifier_node(self.mock_node)
        self.assertEqual(identifier, self.mock_name_node)
        
        # Node without name field
        def no_child_fields(name):
            return None
            
        self.mock_node.child_by_field_name = no_child_fields
        with self.assertRaises(IdentifierNodeNotFound):
            self.language_def.get_identifier_node(self.mock_node)

    def test_get_body_node(self):
        """Test the get_body_node method"""
        # Node with body field
        body = self.language_def.get_body_node(self.mock_node)
        self.assertEqual(body, self.mock_body_node)
        
        # Node without body field
        def no_child_fields(name):
            return None
            
        self.mock_node.child_by_field_name = no_child_fields
        with self.assertRaises(BodyNodeNotFound):
            self.language_def.get_body_node(self.mock_node)

    def test_get_node_label_from_type(self):
        """Test the get_node_label_from_type method"""
        self.assertEqual(self.language_def.get_node_label_from_type("function"), NodeLabels.FUNCTION)
        self.assertEqual(self.language_def.get_node_label_from_type("class"), NodeLabels.CLASS)
        self.assertEqual(self.language_def.get_node_label_from_type("method"), NodeLabels.METHOD)
        self.assertEqual(self.language_def.get_node_label_from_type("unknown"), NodeLabels.UNKNOWN)

    def test_get_language_file_extensions(self):
        """Test the get_language_file_extensions method"""
        extensions = self.language_def.get_language_file_extensions()
        self.assertEqual(extensions, {".mock", ".test"})

    def test_get_parsers_for_extensions(self):
        """Test the get_parsers_for_extensions method"""
        parsers = self.language_def.get_parsers_for_extensions()
        self.assertIn(".mock", parsers)
        self.assertIn(".test", parsers)
        self.assertIsInstance(parsers[".mock"], Parser)
        self.assertIsInstance(parsers[".test"], Parser)

    def test_traverse_and_find_relationships(self):
        """Test the _traverse_and_find_relationships method"""
        # Setup a node hierarchy
        parent_node = MagicMock()
        parent_node.type = "call"
        parent_node.parent = None
        
        child_node = MagicMock()
        child_node.type = "expression"
        child_node.parent = parent_node
        
        # Test relationship found
        relationship_mapping = {"call": RelationshipType.CALLS}
        result = LanguageDefinitions._traverse_and_find_relationships(child_node, relationship_mapping)
        
        self.assertIsInstance(result, FoundRelationshipScope)
        self.assertEqual(result.node_in_scope, parent_node)
        self.assertEqual(result.relationship_type, RelationshipType.CALLS)
        
        # Test no relationship found
        relationship_mapping = {"import": RelationshipType.IMPORTS}
        result = LanguageDefinitions._traverse_and_find_relationships(child_node, relationship_mapping)
        self.assertIsNone(result)

    def test_get_relationship_type(self):
        """Test the get_relationship_type method"""
        # Mock node hierarchy
        parent = MagicMock()
        parent.type = "call"
        
        child = MagicMock()
        child.type = "identifier"
        child.parent = parent
        
        # Configure child's parent chain for traversal
        child.parent = parent
        
        # Test relationship detection
        result = self.language_def.get_relationship_type(MagicMock(), child)
        
        self.assertIsNotNone(result)# filepath: /home/catsss_11/Desktop/QODE/backend/tests/test_language_definitions.py
import unittest
from unittest.mock import MagicMock, patch
import sys
import os
from typing import Dict, Optional, Set

# Add the parent directory to sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../')))

# Import the module to test
from codebase.buildgraph.code_hierarchy.languages.language_definitions import (
    LanguageDefinitions,
    BodyNodeNotFound,
    IdentifierNodeNotFound
)
from codebase.buildgraph.code_hierarchy.languages.FoundRelationshipScope import FoundRelationshipScope
from codebase.buildgraph.graph.node import NodeLabels
from codebase.buildgraph.graph.relationship import RelationshipType
from tree_sitter import Parser, Node


# Mock implementation of LanguageDefinitions for testing
class MockLanguageDefinition(LanguageDefinitions):
    @staticmethod
    def get_language_name() -> str:
        return "mock-language"

    @staticmethod
    def should_create_node(node: Node) -> bool:
        return LanguageDefinitions._should_create_node_base_implementation(node, ["function", "class", "method"])

    @staticmethod
    def get_identifier_node(node: Node) -> Node:
        return LanguageDefinitions._get_identifier_node_base_implementation(node)

    @staticmethod
    def get_body_node(node: Node) -> Node:
        return LanguageDefinitions._get_body_node_base_implementation(node)

    @staticmethod
    def get_relationship_type(node: Node, node_in_point_reference: Node) -> Optional[FoundRelationshipScope]:
        relationships = {
            "call": RelationshipType.CALLS,
            "import": RelationshipType.IMPORTS,
            "extends": RelationshipType.EXTENDS,
        }
        return LanguageDefinitions._traverse_and_find_relationships(node_in_point_reference, relationships)

    @staticmethod
    def get_node_label_from_type(type: str) -> NodeLabels:
        mapping = {
            "function": NodeLabels.FUNCTION,
            "class": NodeLabels.CLASS,
            "method": NodeLabels.METHOD,
        }
        return mapping.get(type, NodeLabels.UNKNOWN)

    @staticmethod
    def get_language_file_extensions() -> Set[str]:
        return {".mock", ".test"}

    @staticmethod
    def get_parsers_for_extensions() -> Dict[str, Parser]:
        parser = Parser()
        return {".mock": parser, ".test": parser}


class TestLanguageDefinitions(unittest.TestCase):
    def setUp(self):
        # Create mock nodes for testing
        self.mock_node = MagicMock()
        self.mock_node.type = "function"
        self.mock_node.start_point = (1, 0)
        self.mock_node.end_point = (2, 0)
        self.mock_name_node = MagicMock()
        self.mock_body_node = MagicMock()
        
        # Configure child node fetching
        def child_by_field_name(name):
            if name == "name":
                return self.mock_name_node
            elif name == "body":
                return self.mock_body_node
            else:
                return None
        
        self.mock_node.child_by_field_name = child_by_field_name
        
        # Create instance of concrete implementation
        self.language_def = MockLanguageDefinition()

    def test_exception_classes(self):
        """Test the custom exception classes"""
        with self.assertRaises(BodyNodeNotFound):
            raise BodyNodeNotFound("Test message")
            
        with self.assertRaises(IdentifierNodeNotFound):
            raise IdentifierNodeNotFound("Test message")

    def test_get_language_name(self):
        """Test the get_language_name method"""
        self.assertEqual(self.language_def.get_language_name(), "mock-language")

    def test_should_create_node(self):
        """Test the should_create_node method"""
        # Node type in the allowed list
        self.mock_node.type = "function"
        self.assertTrue(self.language_def.should_create_node(self.mock_node))
        
        # Node type not in the allowed list
        self.mock_node.type = "variable"
        self.assertFalse(self.language_def.should_create_node(self.mock_node))

    def test_get_identifier_node(self):
        """Test the get_identifier_node method"""
        # Node with name field
        identifier = self.language_def.get_identifier_node(self.mock_node)
        self.assertEqual(identifier, self.mock_name_node)
        
        # Node without name field
        def no_child_fields(name):
            return None
            
        self.mock_node.child_by_field_name = no_child_fields
        with self.assertRaises(IdentifierNodeNotFound):
            self.language_def.get_identifier_node(self.mock_node)

    def test_get_body_node(self):
        """Test the get_body_node method"""
        # Node with body field
        body = self.language_def.get_body_node(self.mock_node)
        self.assertEqual(body, self.mock_body_node)
        
        # Node without body field
        def no_child_fields(name):
            return None
            
        self.mock_node.child_by_field_name = no_child_fields
        with self.assertRaises(BodyNodeNotFound):
            self.language_def.get_body_node(self.mock_node)

    def test_get_node_label_from_type(self):
        """Test the get_node_label_from_type method"""
        self.assertEqual(self.language_def.get_node_label_from_type("function"), NodeLabels.FUNCTION)
        self.assertEqual(self.language_def.get_node_label_from_type("class"), NodeLabels.CLASS)
        self.assertEqual(self.language_def.get_node_label_from_type("method"), NodeLabels.METHOD)
        self.assertEqual(self.language_def.get_node_label_from_type("unknown"), NodeLabels.UNKNOWN)

    def test_get_language_file_extensions(self):
        """Test the get_language_file_extensions method"""
        extensions = self.language_def.get_language_file_extensions()
        self.assertEqual(extensions, {".mock", ".test"})

    def test_get_parsers_for_extensions(self):
        """Test the get_parsers_for_extensions method"""
        parsers = self.language_def.get_parsers_for_extensions()
        self.assertIn(".mock", parsers)
        self.assertIn(".test", parsers)
        self.assertIsInstance(parsers[".mock"], Parser)
        self.assertIsInstance(parsers[".test"], Parser)

    def test_traverse_and_find_relationships(self):
        """Test the _traverse_and_find_relationships method"""
        # Setup a node hierarchy
        parent_node = MagicMock()
        parent_node.type = "call"
        parent_node.parent = None
        
        child_node = MagicMock()
        child_node.type = "expression"
        child_node.parent = parent_node
        
        # Test relationship found
        relationship_mapping = {"call": RelationshipType.CALLS}
        result = LanguageDefinitions._traverse_and_find_relationships(child_node, relationship_mapping)
        
        self.assertIsInstance(result, FoundRelationshipScope)
        self.assertEqual(result.node_in_scope, parent_node)
        self.assertEqual(result.relationship_type, RelationshipType.CALLS)
        
        # Test no relationship found
        relationship_mapping = {"import": RelationshipType.IMPORTS}
        result = LanguageDefinitions._traverse_and_find_relationships(child_node, relationship_mapping)
        self.assertIsNone(result)

    def test_get_relationship_type(self):
        """Test the get_relationship_type method"""
        # Mock node hierarchy
        parent = MagicMock()
        parent.type = "call"
        
        child = MagicMock()
        child.type = "identifier"
        child.parent = parent
        
        # Configure child's parent chain for traversal
        child.parent = parent
        
        # Test relationship detection
        result = self.language_def.get_relationship_type(MagicMock(), child)
        
        self.assertIsNotNone(result)

if __name__ == "__main__":
    unittest.main()