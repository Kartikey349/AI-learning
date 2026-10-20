from langchain.tools import tool
from tools.paths import resolve_work_path

@tool
def read_file(path: str)-> str:
    """
        Read a utf-8 file from the working directory.
        Args:
            path: relative path of the file, eg. 'src/App.js' or 'README.md' or 'data/example.json'
    """

    try:
        file_path = resolve_work_path(path)
    except ValueError as err:
        raise ValueError(f"Path escapes the working dir: {err}")

    try:
        return file_path.read_text(encoding="utf-8")
    except FileNotFoundError:
        raise FileNotFoundError(f"File not found: {path}")
    except PermissionError: 
        raise PermissionError(f"Permission denied: {path}")
    except Exception as err:
        raise Exception(f"Error reading file: {err}")