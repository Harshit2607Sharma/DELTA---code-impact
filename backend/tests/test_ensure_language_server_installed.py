import unittest
from unittest.mock import patch, MagicMock
import sys
import os
import logging

# Add parent directories to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../../backend')))
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../../backend/codebase')))

# Import the function to test
from backend.codebase.buildgraph.utils.ensure_language_server_installed import ensure_language_server_installed


class TestEnsureLanguageServerInstalled(unittest.TestCase):
    """Tests for the ensure_language_server_installed function."""
    
    def setUp(self):
        """Set up test fixtures."""
        # Configure logging to avoid output during tests
        logging.basicConfig(level=logging.CRITICAL)
    
    @patch('backend.codebase.buildgraph.utils.ensure_language_server_installed.SyncLanguageServer')
    def test_ensure_language_server_installed_python(self, mock_sync_language_server):
        """Test installing a language server for Python."""
        # Setup mock
        mock_lsp = MagicMock()
        mock_lsp.start_server.return_value.__enter__ = MagicMock()
        mock_lsp.start_server.return_value.__exit__ = MagicMock()
        mock_sync_language_server.create.return_value = mock_lsp
        
        # Call the function
        ensure_language_server_installed("python")
        
        # Verify SyncLanguageServer.create was called with correct parameters
        mock_sync_language_server.create.assert_called_once()
        args, kwargs = mock_sync_language_server.create.call_args
        
        # Check that config has correct language
        self.assertEqual(kwargs['config'].code_language, "python")
        
        # Verify server was started
        mock_lsp.start_server.assert_called_once()
    
    @patch('backend.codebase.buildgraph.utils.ensure_language_server_installed.SyncLanguageServer')
    @patch('backend.codebase.buildgraph.utils.ensure_language_server_installed.logging')
    def test_ensure_language_server_installed_exception(self, mock_logging, mock_sync_language_server):
        """Test handling of exceptions when installing a language server."""
        # Setup mock to raise exception
        mock_sync_language_server.create.side_effect = Exception("Test error")
        
        # Call the function
        ensure_language_server_installed("javascript")
        
        # Verify error was logged
        mock_logging.getLogger.return_value.error.assert_called_once()
        log_message = mock_logging.getLogger.return_value.error.call_args[0][0]
        self.assertIn("Failed to start language server", log_message)
        self.assertIn("Test error", log_message)
    
    @patch('backend.codebase.buildgraph.utils.ensure_language_server_installed.SyncLanguageServer')
    @patch('backend.codebase.buildgraph.utils.ensure_language_server_installed.os.path.join')
    def test_ensure_language_server_installed_path(self, mock_path_join, mock_sync_language_server):
        """Test that the repository_root_path is set correctly."""
        # Setup mocks
        mock_path_join.return_value = "/mocked/path"
        mock_lsp = MagicMock()
        mock_lsp.start_server.return_value.__enter__ = MagicMock()
        mock_lsp.start_server.return_value.__exit__ = MagicMock()
        mock_sync_language_server.create.return_value = mock_lsp
        
        # Call the function
        ensure_language_server_installed("java")
        
        # Verify SyncLanguageServer.create was called with the right path
        args, kwargs = mock_sync_language_server.create.call_args
        self.assertEqual(kwargs['repository_root_path'], "/mocked/path")
    
    @patch('backend.codebase.buildgraph.utils.ensure_language_server_installed.SyncLanguageServer')
    @patch('backend.codebase.buildgraph.utils.ensure_language_server_installed.MultilspyConfig')
    def test_ensure_language_server_installed_config(self, mock_multilspy_config, mock_sync_language_server):
        """Test that the config is created correctly."""
        # Setup mocks
        mock_config = MagicMock()
        mock_multilspy_config.from_dict.return_value = mock_config
        mock_lsp = MagicMock()
        mock_lsp.start_server.return_value.__enter__ = MagicMock()
        mock_lsp.start_server.return_value.__exit__ = MagicMock()
        mock_sync_language_server.create.return_value = mock_lsp
        
        # Call the function
        ensure_language_server_installed("typescript")
        
        # Verify MultilspyConfig.from_dict was called with correct language
        mock_multilspy_config.from_dict.assert_called_once_with({"code_language": "typescript"})
        
        # Verify SyncLanguageServer.create was called with the right config
        args, kwargs = mock_sync_language_server.create.call_args
        self.assertEqual(kwargs['config'], mock_config)
    
    @patch('backend.codebase.buildgraph.utils.ensure_language_server_installed.SyncLanguageServer')
    def test_ensure_language_server_installed_timeout(self, mock_sync_language_server):
        """Test that the timeout parameter is set correctly."""
        # Setup mock
        mock_lsp = MagicMock()
        mock_lsp.start_server.return_value.__enter__ = MagicMock()
        mock_lsp.start_server.return_value.__exit__ = MagicMock()
        mock_sync_language_server.create.return_value = mock_lsp
        
        # Call the function
        ensure_language_server_installed("ruby")
        
        # Verify SyncLanguageServer.create was called with the right timeout
        args, kwargs = mock_sync_language_server.create.call_args
        self.assertEqual(kwargs['timeout'], 15)


if __name__ == '__main__':
    unittest.main()