# ruff: noqa: T201

from pathlib import Path

cwd = Path.cwd()
file_directory = Path(__file__).parent


def main():
    print(f"Current working directory: {cwd}")
    print(f"File directory: {file_directory}")


if __name__ == "__main__":
    main()
