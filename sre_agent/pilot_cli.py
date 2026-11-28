"""Export an explicitly supplied local pilot record."""
import argparse
import json
from pathlib import Path
from .pilot_reports import export

def main():
    parser = argparse.ArgumentParser(description="Export a local pilot value report")
    parser.add_argument("input", type=Path)
    parser.add_argument("output_directory", type=Path)
    args = parser.parse_args()
    export(json.loads(args.input.read_text(encoding="utf-8")), args.output_directory)

if __name__ == "__main__": main()
