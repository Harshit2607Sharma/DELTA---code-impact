import unittest
from unittest.mock import patch, MagicMock
import os
import sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../../backend')))
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../../backend/codebase')))
from backend.codebase.buildgraph.utils.path_calculator import PathCalculator

class TestPathCalculator(unittest.TestCase):
    def setUp(self):
        self.uri = "file://path/to/file.txt"
        self.path = "/path/to/file.txt"
        self.root_path = "/root/path"
        self.pure_path = "/root/path/subdir/file.txt"
    @patch("os.path.exists")
    def test_uri_to_path(self, mock_uripath):
        mock_uripath.return_value = "path/to/file.txt"
        result = PathCalculator.uri_to_path(self.uri)
        self.assertEqual(result, "path/to/file.txt")
    @patch("os.path.basename")
    @patch("os.path.normpath")
    def test_extract_last_directory(self, mock_normpath, mock_basename):
        mock_normpath.return_value = "subdir"
        mock_basename.return_value = "subdir"
        result = PathCalculator.extract_last_directory(self.path)
        self.assertEqual(result, "/subdir/")
    @patch("os.path.relpath")
    @patch("backend.codebase.buildgraph.utils.path_calculator.PathCalculator.extract_last_directory")
    def test_compute_relative_path_with_prefix(self, mock_extract_last_directory, mock_relpath):
        mock_extract_last_directory.return_value = "/root/"
        mock_relpath.return_value = "subdir/file.txt"
        result = PathCalculator.compute_relative_path_with_prefix(self.pure_path, self.root_path)
        self.assertEqual(result, "/root/subdir/file.txt")
    @patch("os.path.relpath")
    @patch("backend.codebase.buildgraph.utils.path_calculator.PathCalculator.uri_to_path")
    def test_get_relative_path_from_uri(self, mock_uri_to_path, mock_relpath):
        mock_uri_to_path.side_effect = lambda x: x.replace("file://", "")
        mock_relpath.return_value = "subdir/file.txt"
        result = PathCalculator.get_relative_path_from_uri(self.uri, self.uri)
        self.assertEqual(result, "subdir/file.txt")
    @patch("os.path.split")
    def test_get_parent_folder_path(self, mock_split):
        mock_split.return_value = ("path/to", "file.txt")
        result = PathCalculator.get_parent_folder_path(self.path)
        self.assertEqual(result, "/path/to")
if __name__ == "__main__":
    unittest.main()
