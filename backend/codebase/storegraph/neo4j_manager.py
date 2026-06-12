import os
import time
from typing import Any, List

from dotenv import load_dotenv
from neo4j import Driver, GraphDatabase, exceptions
import logging
from sentence_transformers import SentenceTransformer

logger = logging.getLogger(__name__)

load_dotenv()


class Neo4jManager:
    entity_id: str
    repo_id: str
    driver: Driver

    def __init__(
        self,
        repo_id: str = None,
        entity_id: str = None,
        max_connections: int = 50,
        uri: str = None,
        user: str = None,
        password: str = None,
    ):
        uri = uri or os.getenv("NEO4J_URI")
        user = user or os.getenv("NEO4J_USERNAME")
        password = password or os.getenv("NEO4J_PASSWORD")

        retries = 3
        for attempt in range(retries):
            try:
                self.driver = GraphDatabase.driver(uri, auth=(user, password), max_connection_pool_size=max_connections)
                print(f"Connected to Neo4j at {uri} with user {user}")
                break
            except exceptions.ServiceUnavailable as e:
                if attempt < retries - 1:
                    logger.error(f"Failed to connect to Neo4j at {uri} with user {user}. Retrying in {2**attempt} seconds.")
                    time.sleep(2**attempt)  # Exponential backoff
                else:
                    raise e

        self.repo_id = repo_id if repo_id is not None else "default_repo"
        self.entity_id = entity_id if entity_id is not None else "default_user"

    def close(self):
        # Close the connection to the database
        self.driver.close()

    def save_graph(self, nodes: List[Any], edges: List[Any]):
        self.create_nodes(nodes)
        self.create_edges(edges)
        print("Graph saved to Neo4j")

    def create_nodes(self, nodeList: List[Any]):
        # Function to create nodes in the Neo4j database
        with self.driver.session() as session:
            session.write_transaction(
                self._create_nodes_txn, nodeList, 100, repoId=self.repo_id, entityId=self.entity_id
            )

    def create_edges(self, edgesList: List[Any]):
        # Function to create edges between nodes in the Neo4j database
        with self.driver.session() as session:
            session.write_transaction(self._create_edges_txn, edgesList, 100, entityId=self.entity_id)

    @staticmethod
    def _create_nodes_txn(tx, nodeList: List[Any], batch_size: int, repoId: str, entityId: str):
        node_creation_query = """
        CALL apoc.periodic.iterate(
            "UNWIND $nodeList AS node RETURN node",
            "CALL apoc.merge.node(
                node.extra_labels + [node.type, 'NODE'],
                apoc.map.merge(node.attributes, {repoId: $repoId, entityId: $entityId}),
                {},
                {}
            )
            YIELD node as n
            RETURN count(n) as count",
            {batchSize: $batchSize, parallel: false, iterateList: true, params: {nodeList: $nodeList, repoId: $repoId, entityId: $entityId}}
        )
        YIELD batches, total, errorMessages, updateStatistics
        RETURN batches, total, errorMessages, updateStatistics
        """
        result = tx.run(node_creation_query, nodeList=nodeList, batchSize=batch_size, repoId=repoId, entityId=entityId)
        for record in result:
            logger.info(f"Created {record['total']} nodes with embeddings")

    @staticmethod
    def _create_edges_txn(tx, edgesList: List[Any], batch_size: int, entityId: str):
        # Cypher query using apoc.periodic.iterate for creating edges
        edge_creation_query = """
        CALL apoc.periodic.iterate(
            'WITH $edgesList AS edges UNWIND edges AS edgeObject RETURN edgeObject',
            'MATCH (node1:NODE {node_id: edgeObject.sourceId}) 
            MATCH (node2:NODE {node_id: edgeObject.targetId}) 
            CALL apoc.merge.relationship(
            node1, 
            edgeObject.type, 
            {scopeText: edgeObject.scopeText}, 
            {}, 
            node2, 
            {}
            ) 
            YIELD rel RETURN rel',
            {batchSize:$batchSize, parallel:false, iterateList: true, params:{edgesList: $edgesList, entityId: $entityId}}
        )
        YIELD batches, total, errorMessages, updateStatistics
        RETURN batches, total, errorMessages, updateStatistics
        """
        # Execute the query
        result = tx.run(edge_creation_query, edgesList=edgesList, batchSize=batch_size, entityId=entityId)

        # Fetch the result
        for record in result:
            logger.info(f"Created {record['total']} edges")

    def detatch_delete_nodes_with_path(self, path: str):
        with self.driver.session() as session:
            result = session.run(
                """
                MATCH (n {path: $path})
                DETACH DELETE n
                """,
                path=path,
            )
            return result.data()
        
    def vector_search_nodes(self, query_embedding: List[float], top_k: int = 1):
        """
        Perform vector similarity search for nodes using Neo4j's vector index.
        """
        query = """
        CALL db.index.vector.queryNodes('embedding', $top_k, $query_embedding)
        YIELD node, score
        RETURN node.name AS name, labels(node) AS labels, score
        ORDER BY score DESC
        LIMIT $top_k
        """
        with self.driver.session() as session:
            result = session.run(query, query_embedding=query_embedding, top_k=top_k)
            return [{"name": record["name"], "labels": record["labels"], "score": record["score"]} for record in result]

    def create_vector_index(self, index_name: str, label: str, property_name: str, dimensions: int = 384, similarity_function: str = "cosine"):
        """
        Create a vector index for a node property in Neo4j.
        """
        query = f"""
        CREATE VECTOR INDEX {index_name} IF NOT EXISTS
        FOR (n:{label})
        ON (n.{property_name})
        OPTIONS {{
            indexConfig: {{
                `vector.dimensions`: {dimensions},
                `vector.similarity_function`: '{similarity_function}'
            }}
        }}
        """
        with self.driver.session() as session:
            session.run(query)
            print(f"Vector index '{index_name}' created (or already exists).")

    def generate_and_store_embeddings(self, nodes: List[Any]):
        """
        Generate embeddings for nodes and store them in Neo4j.
        """
        embedder = SentenceTransformer('all-MiniLM-L6-v2')  # Initialize the embedding model

        with self.driver.session() as session:
            for node in nodes:
                try:
                    # Generate embedding for the node
                    text_to_embed = f"{node["attributes"]["name"]}"# {node["attributes"]["path"]}"
                    
                    embedding = embedder.encode(text_to_embed).tolist()
                    node["attributes"]["embedding"] = embedding  # Store embedding in the Node object

                    # Update the node in Neo4j
                    query = """
                        MATCH (n:NODE {node_id: $node_id})
                        SET n.embedding = $embedding
                    """
                    #print(node)
                    session.run(query, node_id=node["attributes"]["hashed_id"], embedding=embedding)
                    #print(f"Updated embedding for node: {node["attributes"]["name"]}")
                except Exception as e:
                    logger.error(f"Error updating embedding for node: {node["attributes"]["name"]}. Exception: {e}")

    def clear_graph(self):
        """
        Deletes all nodes and relationships from the Neo4j database.
        """
        with self.driver.session() as session:
            session.run("MATCH (n) DETACH DELETE n")
            print("Graph cleared.")