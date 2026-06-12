import os
import asyncio
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import sys
from pathlib import Path
import dotenv
import logging
from typing import List

Dir = Path(__file__).parent
sys.path.append(str(Dir))

from query.ai2 import process_question

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="DELTA",
    description="Graph-Driven Code Impact Analysis Engine",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Single shared build status — both full and impact analysis update this
build_status = {
    "in_progress": False,
    "message": "Not started",
    "success": False
}

# ─── Request models ────────────────────────────────────────────────────────────

class RepoLink(BaseModel):
    url: str

class Question(BaseModel):
    question: str
    mode: str = "full"          # "full" or "impact" — passed from the frontend

class DiffRequest(BaseModel):
    repo_url: str
    changed_files: List[str]    # list of file paths relative to repo root

# ─── Helpers ──────────────────────────────────────────────────────────────────

def _write_env(repo_url: str):
    """Write .env file into the codebase directory, preserving existing Neo4j/OpenAI creds."""
    env_path = Dir / "codebase" / ".env"
    env_vars_to_preserve = [
        "NEO4J_URI", "NEO4J_USERNAME", "NEO4J_PASSWORD",
        "OPENAI_API_KEY", "OPENAI_BASE_URL",
    ]
    existing_values = {}
    if env_path.exists():
        dotenv.load_dotenv(dotenv_path=env_path)
        for var in env_vars_to_preserve:
            if var in os.environ:
                existing_values[var] = os.environ[var]

    os.environ["ROOT_PATH"] = repo_url
    with open(env_path, "w") as f:
        f.write(f"ROOT_PATH={repo_url}\n")
        for var in env_vars_to_preserve:
            if var in existing_values:
                f.write(f"{var}={existing_values[var]}\n")

# ─── Full analysis ─────────────────────────────────────────────────────────────

@app.post("/submit-repo")
async def submit_repo(repo: RepoLink):
    global build_status

    if build_status["in_progress"]:
        return {"message": "Build already in progress", "success": False}

    try:
        _write_env(repo.url)
        logger.info(f"Full analysis requested for: {repo.url}")

        build_status = {
            "in_progress": True,
            "message": "Building dependency graph…",
            "success": False
        }

        asyncio.create_task(build_graph())
        return {"message": "Full analysis started", "success": True}

    except Exception as e:
        logger.error(f"Error in submit_repo: {str(e)}")
        return {"message": f"Error: {str(e)}", "success": False}


async def build_graph():
    global build_status
    try:
        os.chdir(Dir)
        process = await asyncio.create_subprocess_shell(
            "export PYTHONPATH=$(pwd)/codebase:$(pwd); python3 -m graph_builder",
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE
        )
        stdout, stderr = await process.communicate()

        if process.returncode == 0:
            build_status = {
                "in_progress": False,
                "message": "Dependency graph built successfully.",
                "success": True
            }
        else:
            build_status = {
                "in_progress": False,
                "message": f"Error: {stderr.decode() if stderr else 'Unknown error'}",
                "success": False
            }
    except Exception as e:
        build_status = {
            "in_progress": False,
            "message": f"Error: {str(e)}",
            "success": False
        }

# ─── Impact / diff analysis ────────────────────────────────────────────────────

@app.post("/analyze-diff")
async def analyze_diff(diff: DiffRequest):
    global build_status

    if build_status["in_progress"]:
        return {"message": "Analysis already in progress", "success": False}

    if not diff.changed_files:
        return {"message": "No changed files provided", "success": False}

    try:
        _write_env(diff.repo_url)
        logger.info(f"Impact analysis requested for {len(diff.changed_files)} file(s) in: {diff.repo_url}")

        build_status = {
            "in_progress": True,
            "message": f"Tracing impact across {len(diff.changed_files)} changed file(s)…",
            "success": False
        }

        asyncio.create_task(build_diff_graph(diff.repo_url, diff.changed_files))
        return {"message": "Impact analysis started", "success": True}

    except Exception as e:
        logger.error(f"Error in analyze_diff: {str(e)}")
        return {"message": f"Error: {str(e)}", "success": False}


async def build_diff_graph(repo_url: str, changed_files: List[str]):
    """
    Calls graph_builder with --mode diff and the list of changed files.
    This triggers ProjectGraphDiffCreator in the backend, which builds only
    the subgraph affected by the changed files and marks nodes as
    MODIFIED / ADDED / DELETED with MODIFIED edges between old and new versions.
    """
    global build_status
    try:
        os.chdir(Dir)
        # Join file paths as a comma-separated string for the CLI argument
        files_arg = ",".join(changed_files)

        process = await asyncio.create_subprocess_shell(
            f'export PYTHONPATH=$(pwd)/codebase:$(pwd); '
            f'python3 -m graph_builder --mode diff --files "{files_arg}"',
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE
        )
        stdout, stderr = await process.communicate()

        if process.returncode == 0:
            build_status = {
                "in_progress": False,
                "message": "Impact analysis complete. Ask what breaks.",
                "success": True
            }
        else:
            build_status = {
                "in_progress": False,
                "message": f"Error: {stderr.decode() if stderr else 'Unknown error'}",
                "success": False
            }
    except Exception as e:
        build_status = {
            "in_progress": False,
            "message": f"Error: {str(e)}",
            "success": False
        }

# ─── Status ────────────────────────────────────────────────────────────────────

@app.get("/build-status")
async def get_build_status():
    return build_status

# ─── Query ─────────────────────────────────────────────────────────────────────

@app.post("/query")
async def query(question_data: Question):
    if not build_status["success"]:
        return {
            "response": "Please submit a repository and wait for analysis to complete first.",
            "success": False
        }

    try:
        # Pass mode through so ai2.py can pick the right system prompt
        answer = process_question(question_data.question, mode=question_data.mode)

        if not isinstance(answer, str):
            answer = str(answer)

        return {"response": answer, "success": True}

    except Exception as e:
        logger.error(f"Error processing question: {str(e)}")
        return {"response": f"Error processing question: {str(e)}", "success": False}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("api:app", host="0.0.0.0", port=8000, reload=True)
