from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel
from sqlalchemy import exists, func, select

from kanyomi.app.database import Question, question_data_sources
from kanyomi.app.dependencies import SessionDep

router = APIRouter()


class QuestionRequest(BaseModel):
    """Question request model."""

    sources: list[str]
    rating_low: int | None = None
    rating_high: int | None = None


class QuestionResponse(BaseModel):
    """Question response model."""

    word: str
    context: str
    reading: str
    rating: int


@router.post("/question")
def get_question(request: QuestionRequest, session: SessionDep) -> QuestionResponse:
    """Fetch a single random question matching the given filters."""
    in_sources = exists().where(
        question_data_sources.c.word == Question.word,
        question_data_sources.c.context == Question.context,
        question_data_sources.c.data_source_name.in_(request.sources),
    )
    stamement = select(Question).where(in_sources)

    if request.rating_low is not None:
        stamement = stamement.where(Question.rating >= request.rating_low)
    if request.rating_high is not None:
        stamement = stamement.where(Question.rating <= request.rating_high)

    stamement = stamement.order_by(func.random()).limit(1)
    question = session.execute(stamement).scalar_one_or_none()

    if question is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "No matching question found")
    return QuestionResponse(
        word=question.word,
        context=question.context,
        reading=question.reading,
        rating=question.rating,
    )
