"""Student_Academic_Management - desktop entry point.   Run:  python main.py"""
from pathlib import Path

from data.database import Database
from data.repository import Repository
from seed import seed
from ui.app import App

if __name__ == "__main__":
    repo = Repository(Database(Path(__file__).with_name("app.db")))
    seed(repo)
    App(repo).mainloop()
