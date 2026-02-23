# ruff: noqa: T201

"""Example runner for the egret package."""

import importlib
import os
import sys
from pathlib import Path


def main():
    """Run an example script from the egret package.

    This example runner can be used to run any example script from the command line. If no arguments are provided, a list of available examples will be shown and the user can select which example to run. Alternatively, the index of the example to run can be provided as a command line argument.
    Additionally, there is an option to open the folder containing the example scripts directly from the command line interface or open the example scene in Blender.
    Example usage:

    ```
    python -m egret.examples
    ```

    Or, to run a specific example by providing the index of the example as a command line argument:

    ```
    python -m egret.examples 2
    ```
    """
    current_path = Path(__file__).parent

    example_files = list(current_path.glob("*example*.py"))
    index_open_folder = len(example_files)
    index_open_scene = len(example_files) + 1
    index_exit = len(example_files) + 2

    if len(sys.argv) == 1:
        for i, example_file in enumerate(example_files):
            print(f"{i}: {example_file.stem}")

        print(f"{index_open_folder}: Open folder with example scripts")
        print(f"{index_open_scene}: Open example scene in Blender")
        print(f"{index_exit}: Exit")

        example_index = int(input("Enter the index of the example you want to run: "))
    else:
        example_index = int(sys.argv[1])

    if example_index == index_open_folder:
        os.startfile(current_path)  # noqa: S606
        return

    if example_index == index_open_scene:
        scene_file = current_path / "resources" / "scene.blend"
        if not scene_file.exists():
            print(f"Scene file '{scene_file}' does not exist.")
            return
        os.startfile(scene_file)  # noqa: S606
        return

    if example_index == index_exit:
        return

    if example_index < 0 or example_index >= index_exit:
        print("Invalid index")
        return

    example_file = example_files[example_index]
    module_name = f"egret.examples.{example_file.stem}"
    module = importlib.import_module(module_name)

    example_main = getattr(module, "main", None)
    if example_main is not None:
        example_main()
    else:
        print(f"Could not find 'main' function in module '{module_name}'")


if __name__ == "__main__":
    main()
