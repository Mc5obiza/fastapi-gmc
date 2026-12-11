from openai import AuthenticationError, RateLimitError,APIConnectionError,InternalServerError
import os
from .ai import AIServiceError,get_client
from backend.app.routers.models import FlashCardsResponse
import asyncio
from langchain_core.prompts import ChatPromptTemplate
RETRYABLE = (APIConnectionError,InternalServerError,RateLimitError)
async def generate_flashcard(topics,number_flashcards):
    try:
        llm = get_client()
        flash_prompt = ChatPromptTemplate.from_messages([
            ("system","""You are a flashcard generator.
                    Generate educational flashcards with a front (question/prompt) and a back (answer/explanation).
                    Generate exactly {number_flashcards} flashcards about the requested topic.
                    Make them clear, concise, and factually accurate."""),
            ("human","Generate {number_flashcards} FlashCards about {topics}")
        ])
        flash_chain = (flash_prompt 
                       | llm.with_structured_output(FlashCardsResponse)
                       .with_retry(stop_after_attempt=3))
        response = await flash_chain.ainvoke(
            {
                "topics":topics,"number_flashcards":number_flashcards
            }
        )
    except AuthenticationError as error:
        raise AIServiceError("auth","Invalid API key")
    except RateLimitError as error:
        raise AIServiceError("rate_limit","Rate limited by the provider")
    except Exception as e:
        raise AIServiceError("Unkown",str(e))
    return response
if __name__ == "__main__":
    print(generate_flashcard("math","4"))
