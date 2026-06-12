import unittest
from unittest.mock import MagicMock, patch, call
import os
import sys
from neo4j.exceptions import ServiceUnavailable

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

# Import the class to test
from backend.codebase.storegraph.neo4j_manager import Neo4jManager


class TestNeo4jManager(unittest.TestCase):
    
    @patch('backend.codebase.storegraph.neo4j_manager.GraphDatabase')
    @patch('backend.codebase.storegraph.neo4j_manager.os')
    def test_init_with_env_vars(self, mock_os, mock_graph_db):
        # Setup mock environment variables
        mock_os.getenv.side_effect = lambda x: {
            'NEO4J_URI': 'neo4j://localhost:7687',
            'NEO4J_USERNAME': 'neo4j',
            'NEO4J_PASSWORD': 'password'
        }.get(x)
        
        # Create instance
        manager = Neo4jManager(repo_id="test_repo", entity_id="test_entity")
        
        # Verify GraphDatabase.driver was called with correct parameters
        mock_graph_db.driver.assert_called_once_with(
            'neo4j://localhost:7687',
            auth=('neo4j', 'password'),
            max_connection_pool_size=50
        )
        
        # Verify attributes were set correctly
        self.assertEqual(manager.repo_id, "test_repo")
        self.assertEqual(manager.entity_id, "test_entity")

    @patch('backend.codebase.storegraph.neo4j_manager.GraphDatabase')
    def test_init_with_explicit_params(self, mock_graph_db):
        # Create instance with explicit parameters
        manager = Neo4jManager(
            repo_id="test_repo",
            entity_id="test_entity",
            max_connections=100,
            uri="neo4j://testdb:7687",
            user="testuser",
            password="testpass"
        )
        
        # Verify GraphDatabase.driver was called with correct parameters
        mock_graph_db.driver.assert_called_once_with(
            'neo4j://testdb:7687',
            auth=('testuser', 'testpass'),
            max_connection_pool_size=100
        )

    @patch('backend.codebase.storegraph.neo4j_manager.GraphDatabase')
    @patch('backend.codebase.storegraph.neo4j_manager.time')
    @patch('backend.codebase.storegraph.neo4j_manager.logger')
    def test_init_with_retry(self, mock_logger, mock_time, mock_graph_db):
        # Setup driver to fail on first attempt, succeed on second
        mock_graph_db.driver.side_effect = [
            ServiceUnavailable("Connection refused"),
            MagicMock()
        ]
        
        # Create instance (should retry)
        manager = Neo4jManager()
        
        # Verify driver was called twice
        self.assertEqual(mock_graph_db.driver.call_count, 2)
        
        # Verify time.sleep was called with backoff time
        mock_time.sleep.assert_called_once_with(1) # First retry uses 2^0 = 1 second

    @patch('backend.codebase.storegraph.neo4j_manager.GraphDatabase')
    def test_close(self, mock_graph_db):
        # Setup mock driver
        mock_driver = MagicMock()
        mock_graph_db.driver.return_value = mock_driver
        
        # Create and close manager
        manager = Neo4jManager()
        manager.close()
        
        # Verify driver.close was called
        mock_driver.close.assert_called_once()

    @patch('backend.codebase.storegraph.neo4j_manager.GraphDatabase')
    def test_save_graph(self, mock_graph_db):
        # Setup mock driver
        mock_driver = MagicMock()
        mock_graph_db.driver.return_value = mock_driver
        
        # Create manager
        manager = Neo4jManager()
        
        # Mock create_nodes and create_edges methods
        manager.create_nodes = MagicMock()
        manager.create_edges = MagicMock()
        
        # Call save_graph
        test_nodes = [{"id": "node1"}, {"id": "node2"}]
        test_edges = [{"source": "node1", "target": "node2"}]
        manager.save_graph(test_nodes, test_edges)
        
        # Verify methods were called with correct parameters
        manager.create_nodes.assert_called_once_with(test_nodes)
        manager.create_edges.assert_called_once_with(test_edges)

    @patch('backend.codebase.storegraph.neo4j_manager.GraphDatabase')
    def test_create_nodes(self, mock_graph_db):
        # Setup mock session
        mock_session = MagicMock()
        mock_driver = MagicMock()
        mock_driver.session.return_value.__enter__.return_value = mock_session
        mock_graph_db.driver.return_value = mock_driver
        
        # Create manager
        manager = Neo4jManager(repo_id="test_repo", entity_id="test_entity")
        
        # Call create_nodes
        test_nodes = [{"id": "node1"}, {"id": "node2"}]
        manager.create_nodes(test_nodes)
        
        # Verify session.write_transaction was called with correct parameters
        mock_session.write_transaction.assert_called_once()
        args, kwargs = mock_session.write_transaction.call_args
        self.assertEqual(args[0], Neo4jManager._create_nodes_txn)
        self.assertEqual(args[1], test_nodes)
        self.assertEqual(args[2], 100)
        self.assertEqual(kwargs["repoId"], "test_repo")
        self.assertEqual(kwargs["entityId"], "test_entity")

    @patch('backend.codebase.storegraph.neo4j_manager.GraphDatabase')
    def test_create_edges(self, mock_graph_db):
        # Setup mock session
        mock_session = MagicMock()
        mock_driver = MagicMock()
        mock_driver.session.return_value.__enter__.return_value = mock_session
        mock_graph_db.driver.return_value = mock_driver
        
        # Create manager
        manager = Neo4jManager(entity_id="test_entity")
        
        # Call create_edges
        test_edges = [{"sourceId": "node1", "targetId": "node2", "type": "RELATES_TO"}]
        manager.create_edges(test_edges)
        
        # Verify session.write_transaction was called with correct parameters
        mock_session.write_transaction.assert_called_once()
        args, kwargs = mock_session.write_transaction.call_args
        self.assertEqual(args[0], Neo4jManager._create_edges_txn)
        self.assertEqual(args[1], test_edges)
        self.assertEqual(args[2], 100)
        self.assertEqual(kwargs["entityId"], "test_entity")

    @patch('backend.codebase.storegraph.neo4j_manager.logger')
    def test_create_nodes_txn(self, mock_logger):
        # Setup mock transaction
        mock_tx = MagicMock()
        mock_record = {"total": 2}
        mock_result = MagicMock()
        mock_result.__iter__.return_value = [mock_record]
        mock_tx.run.return_value = mock_result
        
        # Call _create_nodes_txn
        test_nodes = [{"id": "node1"}, {"id": "node2"}]
        Neo4jManager._create_nodes_txn(mock_tx, test_nodes, 100, "test_repo", "test_entity")
        
        # Verify tx.run was called with correct parameters
        mock_tx.run.assert_called_once()
        args, kwargs = mock_tx.run.call_args
        self.assertIn("CALL apoc.periodic.iterate", args[0])  # Ensuring batch processing is called
        self.assertIn("CALL apoc.merge.node", args[0])  # Ensuring node creation logic
        self.assertIn("YIELD node as n", args[0])  # Ensuring return value handling

        self.assertEqual(kwargs["nodeList"], test_nodes)
        self.assertEqual(kwargs["batchSize"], 100)
        self.assertEqual(kwargs["repoId"], "test_repo")
        self.assertEqual(kwargs["entityId"], "test_entity")
        
        # Verify logger was called with correct message
        mock_logger.info.assert_called_once_with("Created 2 nodes with embeddings")

    @patch('backend.codebase.storegraph.neo4j_manager.logger')
    def test_create_edges_txn(self, mock_logger):
        # Setup mock transaction
        mock_tx = MagicMock()
        mock_record = {"total": 1}
        mock_result = MagicMock()
        mock_result.__iter__.return_value = [mock_record]
        mock_tx.run.return_value = mock_result
        
        # Call _create_edges_txn
        test_edges = [{"sourceId": "node1", "targetId": "node2", "type": "RELATES_TO"}]
        Neo4jManager._create_edges_txn(mock_tx, test_edges, 100, "test_entity")
        
        # Verify tx.run was called with correct parameters
        mock_tx.run.assert_called_once()
        args, kwargs = mock_tx.run.call_args
        self.assertIn("CALL apoc.periodic.iterate", args[0])  # Ensuring the core query is present
        self.assertIn("MATCH (node1:NODE", args[0])  # Ensuring node matching logic
        self.assertIn("CALL apoc.merge.relationship", args[0])  # Ensuring relationship creation logic

        self.assertEqual(kwargs["edgesList"], test_edges)
        self.assertEqual(kwargs["batchSize"], 100)
        self.assertEqual(kwargs["entityId"], "test_entity")
        
        # Verify logger was called with correct message
        mock_logger.info.assert_called_once_with("Created 1 edges")

    @patch('backend.codebase.storegraph.neo4j_manager.GraphDatabase')
    def test_detatch_delete_nodes_with_path(self, mock_graph_db):
        # Setup mock session and result
        mock_result = MagicMock()
        mock_result.data.return_value = [{"deleted": 3}]
        mock_session = MagicMock()
        mock_session.run.return_value = mock_result
        mock_driver = MagicMock()
        mock_driver.session.return_value.__enter__.return_value = mock_session
        mock_graph_db.driver.return_value = mock_driver
        
        # Create manager
        manager = Neo4jManager()
        
        # Call detatch_delete_nodes_with_path
        result = manager.detatch_delete_nodes_with_path("/path/to/file")
        
        # Verify session.run was called with correct parameters
        mock_session.run.assert_called_once()
        args, kwargs = mock_session.run.call_args
        self.assertIn("MATCH (n {path: $path})", args[0])
        self.assertIn("DETACH DELETE n", args[0])
        self.assertEqual(kwargs["path"], "/path/to/file")
        
        # Verify result
        self.assertEqual(result, [{"deleted": 3}])

    

    @patch('backend.codebase.storegraph.neo4j_manager.GraphDatabase')
    def test_clear_graph(self, mock_graph_db):
        # Setup mock session
        mock_session = MagicMock()
        mock_driver = MagicMock()
        mock_driver.session.return_value.__enter__.return_value = mock_session
        mock_graph_db.driver.return_value = mock_driver
        
        # Create manager
        manager = Neo4jManager()
        
        # Call clear_graph
        manager.clear_graph()
        
        # Verify session.run was called with correct query
        mock_session.run.assert_called_once_with("MATCH (n) DETACH DELETE n")



if __name__ == "__main__":
    unittest.main()