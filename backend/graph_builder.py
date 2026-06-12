import argparse
import threading
import logging
import tempfile
import shutil
import subprocess
import re
import os
import dotenv

from codebase.buildgraph.graphbuild.graph_builder import GraphBuilder
from codebase.storegraph.neo4j_manager import Neo4jManager
from codebase.buildgraph.main import main_diff
from codebase.buildgraph.project_graph_diff_creator import FileDiff, ChangeType


# ─── Helpers ──────────────────────────────────────────────────────────────────

def is_github_url(url: str) -> bool:
    pattern = r'(https?://)?(www\.)?github\.com/[\w\-]+/[\w\-]+/?'
    return re.match(pattern, url) is not None


def clone_github_repo(github_url: str) -> str | None:
    temp_dir = tempfile.mkdtemp()
    try:
        print(f"[INFO] Cloning GitHub repo: {github_url} into {temp_dir}")
        subprocess.run(['git', 'clone', github_url, temp_dir], check=True)
        return temp_dir
    except subprocess.CalledProcessError as e:
        print(f"[ERROR] Failed to clone repository: {e}")
        shutil.rmtree(temp_dir)
        return None


def clear_graph(graph_manager: Neo4jManager):
    print("[INFO] Clearing existing graph...")
    graph_manager = Neo4jManager(repo_id="repo", entity_id="organization")
    graph_manager.clear_graph()
    graph_manager.close()
    print("[INFO] Graph cleared.")


def save_to_neo4j(relationships, nodes):
    graph_manager = Neo4jManager(repo_id="repo", entity_id="organization")
    print(f"Saving graph with {len(nodes)} nodes and {len(relationships)} relationships")
    graph_manager.save_graph(nodes, relationships)
    graph_manager.close()


def setup_vector_index(nodes):
    neo4j_manager = Neo4jManager(repo_id="repo", entity_id="organization")
    neo4j_manager.generate_and_store_embeddings(nodes)
    neo4j_manager.close()


# ─── Full build ───────────────────────────────────────────────────────────────

def build(root_path: str = None):
    """Full analysis — build the entire dependency graph from scratch."""
    cloned_dir = None
    try:
        if is_github_url(root_path):
            cloned_dir = clone_github_repo(root_path)
            if not cloned_dir:
                print("[ERROR] Could not clone GitHub repository.")
                return
            actual_path = cloned_dir
            print(f"[INFO] Using cloned repo at {actual_path}")
        else:
            actual_path = root_path

        clear_thread = threading.Thread(target=clear_graph, args=(Neo4jManager,))
        clear_thread.start()
        clear_thread.join()

        graph_builder = GraphBuilder(
            root_path=actual_path,
            extensions_to_skip=[".json"],
            names_to_skip=["__pycache__"]
        )
        graph = graph_builder.build()
        relationships = graph.get_relationships_as_objects()
        nodes = graph.get_nodes_as_objects()
        save_to_neo4j(relationships, nodes)

    finally:
        if cloned_dir:
            print(f"[INFO] Cleaning up temporary directory: {cloned_dir}")
            shutil.rmtree(cloned_dir)


# ─── Diff / impact build ──────────────────────────────────────────────────────

def build_diff(root_path: str, changed_files: list[str]):
    """
    Impact analysis — build only the subgraph affected by changed_files.

    Each path in changed_files is treated as MODIFIED by default.
    FileDiff.diff_text is empty string because we do not have the raw git diff
    at this point — ProjectGraphDiffCreator re-parses the file from disk.
    ProjectGraphDiffCreator will mark downstream callers and class dependents
    automatically via the LSP reference resolution pass.
    """
    cloned_dir = None
    try:
        if is_github_url(root_path):
            cloned_dir = clone_github_repo(root_path)
            if not cloned_dir:
                print("[ERROR] Could not clone GitHub repository.")
                return
            actual_path = cloned_dir
            print(f"[INFO] Using cloned repo at {actual_path}")
        else:
            actual_path = root_path

        # Build FileDiff objects — one per changed file
        # diff_text is empty: ProjectGraphDiffCreator reads current file state from disk
        file_diffs = [
            FileDiff(
                path=os.path.join(actual_path, f.lstrip("/")),
                diff_text="",
                change_type=ChangeType.MODIFIED,
            )
            for f in changed_files
            if f.strip()
        ]

        if not file_diffs:
            print("[ERROR] No valid file paths provided for impact analysis.")
            return

        print(f"[INFO] Running impact analysis on {len(file_diffs)} file(s):")
        for fd in file_diffs:
            print(f"       {fd.path}")

        # main_diff handles LSP startup, ProjectGraphDiffCreator build, and Neo4j save
        main_diff(file_diffs=file_diffs, root_uri=actual_path)

    finally:
        if cloned_dir:
            print(f"[INFO] Cleaning up temporary directory: {cloned_dir}")
            shutil.rmtree(cloned_dir)


# ─── Entry point ──────────────────────────────────────────────────────────────

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    dotenv.load_dotenv()

    parser = argparse.ArgumentParser(description="DELTA graph builder")
    parser.add_argument(
        "--mode",
        choices=["full", "diff"],
        default="full",
        help="full = build entire repo graph; diff = impact analysis on changed files only"
    )
    parser.add_argument(
        "--files",
        default="",
        help="Comma-separated list of changed file paths (relative to repo root). Used with --mode diff."
    )
    args = parser.parse_args()

    root_path = os.getenv("ROOT_PATH")
    print(f"[INFO] DELTA graph builder — mode={args.mode}, root={root_path}")

    if args.mode == "diff":
        if not args.files:
            print("[ERROR] --mode diff requires --files to be set.")
            exit(1)
        changed_files = [f.strip() for f in args.files.split(",") if f.strip()]
        print(f"[INFO] Changed files: {changed_files}")
        build_diff(root_path=root_path, changed_files=changed_files)
    else:
        build(root_path=root_path)
