import unittest
import os
import sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../../backend')))
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../../backend/codebase')))
from backend.codebase.buildgraph.format_verifier import FormatVerifier

class TestFormatVerifier(unittest.TestCase):
    def test_is_path_uri_with_file_uri(self):
        # Test with a valid file URI
        path = "file:///home/arham/blarify/example.py"
        self.assertTrue(FormatVerifier.is_path_uri(path))
    
    def test_is_path_uri_with_non_file_uri(self):
        # Test with an HTTP URI
        path = "http://example.com/file.py"
        self.assertFalse(FormatVerifier.is_path_uri(path))
    
    def test_is_path_uri_with_regular_path(self):
        # Test with a regular file path
        path = "/home/arham/blarify/example.py"
        self.assertFalse(FormatVerifier.is_path_uri(path))
    
    def test_is_path_uri_with_empty_string(self):
        # Test with an empty string
        path = ""
        self.assertFalse(FormatVerifier.is_path_uri(path))

if __name__ == '__main__':
    unittest.main()