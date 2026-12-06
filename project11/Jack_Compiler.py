#!/usr/bin/env python3
import sys
from pathlib import Path

from Compilation_Engine import CompilationEngine


def jack_compiler(file_path: str):
    path = Path(file_path)

    if path.is_file():
        output_file = file_path.replace(".jack", ".vm")

        compilation_engine = CompilationEngine(str(path), str(output_file))
        compilation_engine.compile_class()

    elif path.is_dir():
        print("Compiling file:\n")

        for file in path.glob("*.jack"):
            output_file = file.with_suffix(".vm")
            compilation_engine = CompilationEngine(str(file), str(output_file))

            print(f"✓\t{file}")

            compilation_engine.compile_class()

    else:
        print(f"Error: {file_path} is not a valid file or directory.")
        sys.exit(1)

    print("\nFinished compiling ☻")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print(f"Usage: {sys.argv[0]} [path to file/directory]")
        sys.exit(1)

    jack_compiler(sys.argv[1])
