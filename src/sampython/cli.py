
"""SamPython command-line interface."""

import argparse
import code
import platform
import subprocess
import sys
from pathlib import Path

from sampython import __version__


def start_shell():
    """Start interactive Python shell."""

    banner = (
        f"\nSamPython {__version__}\n"
        f"Python {sys.version.split()[0]}\n"
        "Type exit() to quit.\n"
    )

    code.interact(banner=banner)


def run_file(filename):
    """Execute a Python file."""

    path = Path(filename).expanduser().resolve()

    if not path.is_file():
        print(f"Error: File not found: {path}")
        return 1

    if path.suffix != ".py":
        print("Error: Please provide a .py file.")
        return 1

    result = subprocess.run(
        [sys.executable, str(path)],
        cwd=str(path.parent),
        check=False
    )

    return result.returncode


def doctor():
    """Display Python environment information."""

    import importlib.util

    modules = [
        "os",
        "sys",
        "json",
        "sqlite3",
        "ssl",
        "asyncio",
        "tkinter",
        "venv",
        "curses",
        "readline",
    ]

    print("\n========== SAM PYTHON ==========")
    print("Version:", __version__)
    print("Python:", sys.version)
    print("Executable:", sys.executable)
    print("Implementation:", platform.python_implementation())
    print("Architecture:", platform.machine())
    print("Platform:", platform.platform())

    print("\n========== MODULES ==========")

    for name in modules:
        try:
            available = (
                importlib.util.find_spec(name) is not None
            )
        except (ImportError, ValueError, ModuleNotFoundError):
            available = False

        print(
            f"{name:15}",
            "AVAILABLE" if available else "NOT AVAILABLE"
        )

    print("\n========== SAM PYTHON ==========")
    print("Environment check completed.")


def start_gui(port):
    """Start browser-based GUI."""

    from sampython.webui import start_server

    start_server(port)


def main():
    parser = argparse.ArgumentParser(
        prog="sampython",
        description="SamPython Development Environment"
    )

    parser.add_argument(
        "--version",
        action="version",
        version=f"SamPython {__version__}"
    )

    commands = parser.add_subparsers(
        dest="command"
    )

    commands.add_parser(
        "shell",
        help="Start Python interactive terminal"
    )

    run_parser = commands.add_parser(
        "run",
        help="Run a Python file"
    )

    run_parser.add_argument("filename")

    commands.add_parser(
        "doctor",
        help="Check Python environment"
    )

    gui_parser = commands.add_parser(
        "gui",
        help="Start SamPython graphical interface"
    )

    gui_parser.add_argument(
        "--port",
        type=int,
        default=8765
    )

    args = parser.parse_args()

    if args.command == "shell":
        start_shell()

    elif args.command == "run":
        sys.exit(run_file(args.filename))

    elif args.command == "doctor":
        doctor()

    elif args.command == "gui":
        start_gui(args.port)

    else:
        parser.print_help()


if __name__ == "__main__":
    main()
  
