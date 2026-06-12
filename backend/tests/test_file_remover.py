import unittest
from unittest.mock import patch, MagicMock
import os
import sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../../backend')))
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../../backend/codebase')))

from backend.codebase.buildgraph.utils.file_remover import FileRemover

class TestFileRemover(unittest.TestCase):
    def setUp(self):
        self.root_path = "/mock/path"
        self.file_name = "test_file.txt"
        self.file_path = os.path.join(self.root_path, self.file_name)

    @patch("os.path.exists")
    @patch("os.rename")
    def test_soft_delete_if_exists_file_exists(self, mock_rename, mock_exists):
        mock_exists.return_value = True
        FileRemover.soft_delete_if_exists(self.root_path, self.file_name)
        mock_rename.assert_called_once_with(self.file_path, f"{self.file_path}.deleted")

    @patch("os.path.exists")
    @patch("os.rename")
    def test_soft_delete_if_exists_file_does_not_exist(self, mock_rename, mock_exists):
        mock_exists.return_value = False
        FileRemover.soft_delete_if_exists(self.root_path, self.file_name)
        mock_rename.assert_not_called()

if __name__ == "__main__":
    unittest.main()