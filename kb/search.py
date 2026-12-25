import sys

from .tools import build_tools

if __name__ == "__main__":
    tools = build_tools()
    tag = sys.argv[2] if len(sys.argv) > 2 else None
    for hit in tools.store.search(sys.argv[1], tools.top_k, tag):
        print(f"{hit['distance']:.3f}  {hit['path']}  |  {hit['heading']}")
