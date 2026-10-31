from pathlib import Path
import subprocess

workspace = Path(__file__).resolve().parent

def list_files(path: str = ".") -> dict:
    directory = (workspace / path).resolve()

    if not directory.is_relative_to(workspace.resolve()):
        raise PermissionError("Path outside workspace is forbidden")

    if not directory.is_dir():
        raise ValueError("Directory does not exist")

    items = [
        {
            "name": item.name,
            "type": "directory" if item.is_dir() else "file"
        } for item in directory.iterdir()
    ]
    return {"success": True, "items": items}

def read_file(path: str)-> dict:
    file_path = workspace/path

    if not file_path.is_file():
        raise FileNotFoundError("File does not exist")

    return {
        "success": True,
        "path": path,
        "content": file_path.read_text(encoding="utf-8"),
    }

def create_file(path: str, content: str = "") -> dict:
    """Create a new file. Never overwrite an existing file."""

    file_path = workspace/path

    with file_path.open("x", encoding="utf-8") as file:
        file.write(content)

    return {"success": True, "message": f"Wrote {path}"}

def write_file(path: str, content: str = "") -> dict:
    file_path = workspace/path

    with file_path.open("w", encoding="utf-8") as file:
        file.write(content)

    return {"success": True, "message": f"Wrote {path}"}

def edit_file(path: str, content: str = "")-> dict:
    """Replace one exact section of an existing file."""
    file_path = (workspace/path).resolve()

    if not file_path.is_relative_to(workspace.resolve()):
        raise PermissionError("Path outside workspace is forbidden")

    if not file_path.is_file():
        raise FileNotFoundError(f"File does not exist: {path}")

    file_path.write_text(content, encoding="utf-8")

    return {
        "success": True,
        "message": f"Updated {path}"
    }

def delete_file(path: str) -> dict:
    target = (workspace / path).resolve()

    if not target.is_relative_to(workspace.resolve()):
        raise PermissionError("Path outside workspace is forbidden")

    if not target.exists():
        raise FileNotFoundError(
            f"Path does not exist: {path}"
        )

    if not target.is_file():
        raise ValueError("Only files can be deleted")

    target.unlink()

    return {
        "success": True,
        "message": f"successfully deleted {path}"
    }


def run_command(command: str):
    """Run an approved terminal command inside the workspace."""

    allowed_commands = {
        "python",
        "python -m pip",
        "pip",
        "npm",
        "node",
        "pytest",
        "git",
        "mkdir",
    }

    command_name = command.strip().split()[0]

    if command_name not in allowed_commands:
        raise PermissionError("Command is not allowed")
    
    result = subprocess.run(
        command,
        cwd=workspace,
        capture_output=True,
        text=True,
        timeout=30,
        shell=True,
    )

    return {
        "success": result.returncode == 0,
        "returncode": result.returncode,
        "stdout": result.stdout[:10000],
        "stderr": result.stderr[:10000],
    }

    



AVAILABLE_TOOLS = {
    "create_file": create_file,
    "write_file": write_file,
    "list_files": list_files,
    "read_file": read_file,
    "edit_file": edit_file,
    "delete_file": delete_file,
    "run_command": run_command
}


TOOLS_DEFINITION = [
    {
        "type": "function",
        "function": {
            "name": "create_file",
            "description": (
                "Create a new file inside the workspace with the "
                "provided content. Does not overwrite an existing file."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": (
                            "Relative path of the file to create, "
                            "for example hello.txt or src/main.py."
                        ),
                    },
                    "content": {
                        "type": "string",
                        "description": "Content to write into the new file.",
                    },
                },
                "required": ["path"],
                "additionalProperties": False,
            },
        },
    },
    {
            "type": "function",
            "function": {
                "name": "write_file",
                "description": (
                    "write into a existing file inside the workspace with the "
                    "provided content. Does not overwrite an existing file."
                ),
                "parameters": {
                    "type": "object",
                    "properties": {
                        "path": {
                            "type": "string",
                            "description": (
                                "Relative path of the file to write in, "
                                "for example hello.txt or src/main.py."
                            ),
                        },
                        "content": {
                            "type": "string",
                            "description": "Content to write into the file.",
                        },
                    },
                    "required": ["path"],
                    "additionalProperties": False,
                },
            },
        },
    
{
    "type": "function",
    "function": {
        "name": "list_files",
        "description": (
            "List files and subdirectories in the workspace "
            "or a specified subdirectory. Use this to inspect "
            "available files before creating or modifying them."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "path": {
                    "type": "string",
                    "description": (
                        "Relative directory path inside the workspace. "
                        "Use '.' for the workspace root."
                    ),
                }
            },
            "required": [],
            "additionalProperties": False,
        },
    },
},

{
    "type": "function",
    "function": {
        "name": "read_file",
        "description": (
            "Read and return the complete text content of an existing "
            "file inside the workspace. Use this to inspect a file "
            "before modifying it."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "path": {
                    "type": "string",
                    "description": (
                        "Relative path of the file to read, "
                        "for example hello.txt or src/main.py."
                    ),
                }
            },
            "required": ["path"],
            "additionalProperties": False,
        },
    },
},
{
    "type": "function",
    "function": {
        "name": "edit_file",
        "description": (
            "Update an existing file with its complete modified content. "
            "Use read_file first to understand the existing code. "
            "Preserve unrelated code and apply the user's requested changes. "
            "The content argument must contain the entire updated file."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "path": {
                    "type": "string",
                    "description": "Relative path of the existing file."
                },
                "content": {
                    "type": "string",
                    "description": "Complete updated file content."
                }
            },
            "required": ["path", "content"],
            "additionalProperties": False
        }
    }
},

{
    "type": "function",
    "function": {
        "name": "delete_file",
        "description": (
            "Delete an existing file inside the authorized workspace. "
            "Use this only when the user explicitly requests file deletion. "
            "This tool deletes files only, not directories. "
            "Check the file path before calling this tool."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "path": {
                    "type": "string",
                    "description": (
                        "Relative path of the existing file to delete, "
                        "for example hello.txt or src/main.py."
                    ),
                }
            },
            "required": ["path"],
            "additionalProperties": False,
        },
    },
},
{
    "type": "function",
    "function": {
        "name": "run_command",
        "description": (
            "Run an approved terminal command inside the project workspace. "
            "Use it to execute programs, run tests, create directories, "
            "initialize projects, and install dependencies when permitted. "
            "Inspect the command and its risks before execution."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "command": {
                    "type": "string",
                    "description": (
                        "The terminal command to execute in the workspace."
                    )
                }
            },
            "required": ["command"],
            "additionalProperties": False
        }
    }
}

]
