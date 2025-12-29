from typing import Optional , List
from pydantic import BaseModel, Field
from enum import Enum

class DatabaseType(str , Enum):
     SQLITE = "sqlite"
     MYSQL = "mysql"

class MySQLConfig(BaseModel):
    host:Optional[str] = Field(None, description="MySQL host")
    user:Optional[str] = Field(None, description="MySQL username")
    password:Optional[str] = Field(None, description="MySQL password")
    database:Optional[str] = Field(None, description="MySQL database-name")

class ChatRequest (BaseModel):
    user_query: str = Field(..., description = "Natural language query")
    api_key: str = Field(..., min_length = 1)
    db_type: DatabaseType = Field(default = DatabaseType.SQLITE)
    mysql_config:Optional[MySQLConfig] = None
    session_id:Optional[str] = None


class ChatResponse(BaseModel):
    success:bool
    query:str
    sql_query:Optional[str]
    result:Optional[str]
    error:Optional[str]
    session_id:str

   
class HistoryResponse(BaseModel):
    session_id:str
    messages:List[dict]

