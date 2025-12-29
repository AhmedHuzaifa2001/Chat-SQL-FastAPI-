from pathlib import Path
from sqlalchemy import create_engine
import sqlite3
from langchain_community.utilities import SQLDatabase
from models import *


def configure_db(db_uri: DatabaseType, host: str = None, user: str = None, 
                 password: str = None, db: str = None) -> SQLDatabase:
        
    
        if db_uri == DatabaseType.SQLITE:
            # Connect to the local student.db file in read-only mode
            dbfilepath = (Path(__file__).parent / "student.db").absolute()
            print(f"Connecting to SQLite DB at: {dbfilepath}")
            creator = lambda: sqlite3.connect(f"file:{dbfilepath}?mode=ro", uri=True)
            return SQLDatabase(create_engine("sqlite:///", creator=creator))
        
        elif db_uri == DatabaseType.MYSQL:
            # Check if all MySQL details are provided
            if not (host and user and password and db):
                raise ValueError("MySQL details required: host, user, password, database")
                
            # Connect to MySQL
            print(f"Connecting to MySQL DB: {user}@{host}/{db}")
            return SQLDatabase(create_engine(f"mysql+mysqlconnector://{user}:{password}@{host}/{db}"))
    