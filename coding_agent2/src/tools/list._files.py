from langchain.tools import tool
from config.config import get_work_dir
from tools.paths import resolve_work_path
import json
import os
from pathlib import Path

@tool
def list_files(path:str = ".")-> str:
    """
    List files and directories under given path inside working directory

    Args:
        path: Relative directory to list, Default to  the working directory root.
    """
    work_dir = get_work_dir()

    try:
        base_path = resolve_work_path(path)
    except ValueError as err:
        return json.dumps({"error" : f"Outside the working dir: {err}"})

    if not base_path.exists():
        return json.dumps({"error": f"Path {path!r} is not a directory"})
    if not base_path.is_dir():
        return json.dumps({"error": f"Path {path!r} is not a directory"})

    result: list[str] = []

    for root, dirs, files in os.walk(base_path):
        root_path = Path(root)
        rel_root = root_path.relative_to(work_dir)

        for dir_name in sorted(dirs):
            result.append(f"{(rel_root / dir_name).as_posix()}/")
        for file_name in sorted(files):
            result.append(f"{(rel_root / file_name).as_posix()}")
    return json.dumps(result)
     