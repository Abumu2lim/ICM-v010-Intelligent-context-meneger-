import argparse
import uvicorn
from .core import ICM
from .dashboard import create_app


def main():
    parser = argparse.ArgumentParser(prog="icm")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("init", help="Initialize the local database")
    dash = sub.add_parser("dashboard", help="Run the web dashboard")
    dash.add_argument("--host", default="127.0.0.1")
    dash.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()

    if args.command == "init":
        ICM(enable_embeddings=False)
        print("ICM database initialized.")
    elif args.command == "dashboard":
        uvicorn.run(create_app(), host=args.host, port=args.port)
