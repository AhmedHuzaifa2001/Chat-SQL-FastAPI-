from fastapi import FastAPI , HTTPException
from langchain_groq import ChatGroq
from models import *
from db import *
from fastapi.middleware.cors import CORSMiddleware
from langchain_community.agent_toolkits import create_sql_agent
from langchain_classic.agents import AgentType
from langchain_community.agent_toolkits.sql.toolkit import SQLDatabaseToolkit
import uuid
from typing import Dict, List
from langchain_core.messages import HumanMessage, AIMessage
from langchain_core.prompts import ChatPromptTemplate

app = FastAPI(title = "SQl-Chat")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"]
)

chat_session: Dict[str , List[dict]] = {}

## Testing endpoint
@app.get("/")
def api_check():
    return {"status":"API is running!!"}


@app.get("/history/{session_id}" , response_model = HistoryResponse)
def get_chat_history(session_id: str):
    if session_id in chat_session:
        return HistoryResponse(
            session_id = session_id,
            messages = chat_session[session_id]
        )
           
    else:
        return HistoryResponse(
            session_id = session_id,
            messages = []
        )

@app.delete("/history/{session_id}")
def clear_chat_history(session_id: str):
    if session_id in chat_session:
        del chat_session[session_id]
        return {"message": "History cleared successfully", "session_id": session_id}
    else:
        return {"message": "Session not found", "session_id": session_id}


@app.post("/chat" , response_model = ChatResponse)
def chat_with_sql(request:ChatRequest):
    try:
        user_query = request.user_query
        api_key = request.api_key
        db_type = request.db_type
        session_id = request.session_id

        if not session_id:
            session_id = str(uuid.uuid4())

        if session_id not in chat_session: ## session_id = "abc-123"   Generated for new user
            chat_session[session_id] = []  # Now: chat_sessions = {"abc-123": []}

        history = chat_session[session_id]

        # Convert stored history to LangChain message format
        chat_history = []
        for msg in history:
            if msg["role"] == "user":
                chat_history.append(HumanMessage(content=msg["content"]))
            elif msg["role"] == "assistant":
                chat_history.append(AIMessage(content=msg["content"]))


        if db_type == DatabaseType.MYSQL:
            mysql_config = request.mysql_config
            if not mysql_config:
                raise HTTPException(status_code=400, detail="MySQL config required")
            
            database = configure_db(
                db_uri = db_type,
                host = mysql_config.host,
                user = mysql_config.user,
                password = mysql_config.password,
                db = mysql_config.database
            )
        else:
            database = configure_db(db_uri = db_type)


        if not api_key:
            raise HTTPException(status_code=400, detail="Api Key is Required!!")

        llm = ChatGroq(
        model="llama-3.3-70b-versatile", 
        api_key=api_key,                 
        temperature=0
    )
        
        toolkit = SQLDatabaseToolkit(db=database, llm=llm)
        
        # System message to help agent understand chat history
        system_message = """You are a SQL assistant with access to conversation history.
                        - Answer SQL questions by querying the database using the available tools
                        - For questions about previous conversation (like "what was my first question"), refer to the chat_history parameter provided to you
                        - The chat_history contains previous questions and answers from this session
                        - Do NOT search the database for conversation history - it's provided separately in chat_history"""
        
        agent = create_sql_agent(
        llm=llm,
        toolkit=toolkit,
        verbose=True,
        agent_type=AgentType.ZERO_SHOT_REACT_DESCRIPTION,
        prefix=system_message
    )


        result = agent.invoke({"input":user_query , "chat_history":chat_history})

        # Add current conversation to history
        chat_session[session_id].append({"role": "user", "content": user_query})
        chat_session[session_id].append({"role": "assistant", "content": result["output"]})

        return ChatResponse(
        success=True,
        query=user_query,
        sql_query=None,  
        result=result["output"],  
        error=None,
        session_id=session_id
        )
    
    except Exception as e:
        return ChatResponse(
            success = False,
            query = user_query,
            sql_query = None,
            result = None,
            error = str(e),
            session_id=session_id if 'session_id' in locals() else ""
        )
    



if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app" , host = "localhost" , port = 8000 , reload = True)

