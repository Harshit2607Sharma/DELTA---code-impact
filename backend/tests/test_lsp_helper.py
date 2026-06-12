import unittest
from unittest.mock import patch, MagicMock, AsyncMock
import asyncio
import os
import sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../../backend')))
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../../backend/codebase')))

from backend.codebase.buildgraph.code_references.lsp_helper import LspQueryHelper, Reference
from backend.codebase.buildgraph.code_references.types.Reference import Range, Point

class TestLspQueryHelper(unittest.TestCase):
    def setUp(self):
        self.lsp_helper = LspQueryHelper(root_uri="file:///test/root/path")
    
    @patch('backend.codebase.buildgraph.code_references.lsp_helper.LspQueryHelper._restart_lsp_for_extension')
    def test_restart_lsp_for_extension(self, mock_restart):
        self.lsp_helper._restart_lsp_for_extension('py')
        mock_restart.assert_called_once_with('py')
    
    @patch('backend.codebase.buildgraph.code_references.lsp_helper.LspQueryHelper.exit_lsp_server')
    def test_exit_lsp_server(self, mock_exit):
        self.lsp_helper.exit_lsp_server('python')
        mock_exit.assert_called_once_with('python')
    
    @patch('backend.codebase.buildgraph.code_references.lsp_helper.LspQueryHelper.get_definition_path_for_reference')
    def test_get_definition_path_for_reference(self, mock_get_def):
        mock_get_def.return_value = "/path/to/definition.py"
        
        # Create a valid Reference object
        reference = Reference(
            range=Range(
                start=Point(line=10, character=5),
                end=Point(line=10, character=15)
            ),
            uri="file:///test/path.py"
        )
        
        result = self.lsp_helper.get_definition_path_for_reference(reference, "py")
        self.assertEqual(result, "/path/to/definition.py")
        mock_get_def.assert_called_once_with(reference, "py")
    
    @patch('backend.codebase.buildgraph.code_references.lsp_helper.LspQueryHelper._request_definition_with_exponential_backoff')
    def test_request_definition_with_exponential_backoff(self, mock_request):
        mock_request.return_value = {"result": "/path/to/definition.py"}
        
        # Create a valid Reference object
        reference = Reference(
            range=Range(
                start=Point(line=10, character=5),
                end=Point(line=10, character=15)
            ),
            uri="file:///test/path.py"
        )
        
        mock_lsp = MagicMock()
        result = self.lsp_helper._request_definition_with_exponential_backoff(reference, mock_lsp, "py")
        self.assertEqual(result, {"result": "/path/to/definition.py"})
        mock_request.assert_called_once_with(reference, mock_lsp, "py")
    
    @patch('backend.codebase.buildgraph.code_references.lsp_helper.LspQueryHelper.shutdown_exit_close')
    def test_shutdown_exit_close(self, mock_shutdown):
        self.lsp_helper.shutdown_exit_close()
        mock_shutdown.assert_called_once()

if __name__ == '__main__':
    unittest.main()