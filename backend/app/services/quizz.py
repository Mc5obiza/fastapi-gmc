from openai import OpenAI,AuthenticationError,RateLimitError,APIConnectionError,InternalServerError
import os   
from .ai import AIServiceError,get_client
from backend.app.routers.models import QuizzResponse
from langchain_core.prompts import ChatPromptTemplate
import asyncio
from backend.app.services.rag.retrieval import grounding
RETRYABLE = (APIConnectionError,InternalServerError,RateLimitError)
async def generate_quizz(subject,number_quizzes,number_options,context):
    try:
        llm = get_client()
        quizz_prompt = ChatPromptTemplate.from_messages([
            ("system","""You are a quiz generator.
            Generate multiple-choice quiz questions.
            Each question must have exactly {number_options} options and exactly one correct answer.
            Make the questions relevant to the requested topic and factually accurate
            {grounding}"""),
            ("human","Generate {number_quizzes} questions about {subject}")
        ])
        quizz_chain = quizz_prompt | llm.with_structured_output(QuizzResponse).with_retry(stop_after_attempt=3)
        response = await quizz_chain.ainvoke(
            {
                "number_options":number_options,
                "number_quizzes":number_quizzes,
                "subject":subject,
                "grounding":grounding(context)
            }
        )
        return response
    except AuthenticationError as error:
        raise AIServiceError("auth","Invalid API key")
    except RateLimitError as error:
        raise AIServiceError("rate_limit","Rate limited by the provider")
    except Exception as e:
        raise AIServiceError("Unkown",str(e))


if __name__ == "__main__":
    print(generate_quizz("math","4","4"))
