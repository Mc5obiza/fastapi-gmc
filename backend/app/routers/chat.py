from fastapi import HTTPException, APIRouter,Depends
from fastapi.responses import StreamingResponse
from .models import ChatResponse,ChatRequest
from backend.app.services.ai import call_llm,AIServiceError,stream
from backend.app.services.errors import ai_error_http
from backend.app.services.db.crud import add_message,get_messages,update_title
from backend.app.services.db.database import get_db
from backend.app.services.db import models
from backend.app.dependencies import get_current_user
from sqlalchemy.orm import Session
from backend.app.services.rate_limit import enforce
from backend.app.services.rag.retrieval import *

MAX_MESSAGES = 20
router = APIRouter(prefix="/chat",
                   tags = ["chat"])
@router.post("/",response_model=ChatResponse)
async def chat(request:ChatRequest,db:Session = Depends(get_db),
         current_user:models.User = Depends(get_current_user)):
    enforce(f'chat:{current_user.id}',20,60)
    history = []
    if request.conversation_id is not None:
        messages = get_messages(db,request.conversation_id,current_user.id,limit = MAX_MESSAGES)
        history = [{"role":msg.role,"content":msg.content} for msg in messages]
    clean_msg = request.message.strip()
    if not clean_msg:
        raise HTTPException(status_code=400,
                            detail="Message can not be empty")
    try:
        context = ""
        sources = []
        if request.document_ids:
            try:
                filenames = owned_filenames(db,current_user.id,request.document_ids)
            except LookupError:
                 raise HTTPException(status_code=404,detail="Document not found")
            hits = retrieve(current_user.id,clean_msg,request.document_ids)
            context = build_context(hits,filenames) or "No relevent passage was found"
            sources = build_sources(hits,filenames)
        result = await call_llm(history,clean_msg,context)
        message_id,conversation_id = add_message(db,current_user.id,"user",clean_msg,conversation_id=request.conversation_id)
        convesation = update_title(db,current_user.id,conversation_id,result.title)
        message_id,conversation_id = add_message(db,current_user.id,"assistant",result.answer,conversation_id=conversation_id)
    except AIServiceError as error:
        raise ai_error_http(error)
    # return ChatResponse(**result)
    return ChatResponse(
         title=result.title,
         answer = result.answer,
         conversation_id=conversation_id,
         sources = sources
    )



@router.post("/stream")
async def stream_chat(request: ChatRequest,db : Session = Depends(get_db),current_user : models.User = Depends(get_current_user)):
     history = []
     if request.conversation_id is not None:
            messages = get_messages(db,request.conversation_id,current_user.id,limit = MAX_MESSAGES)
            history = [{"role":msg.role,"content":msg.content} for msg in messages]
     clean_msg = request.message.strip()
     if not clean_msg:
          raise HTTPException(status_code=400,
                            detail="Message can not be empty")
     return StreamingResponse(
        stream(history,clean_msg),
        media_type = "text/event-stream",
        headers={
             "Connection":"keep-alive",
        }
     )