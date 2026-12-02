"""Проекты Blue Carbon: объекты, этапы и деньги для диаграммы Ганта."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from .. import models
from ..database import get_db
from ..deps import get_current_user
from ..services import bc_projects, taskbot

router = APIRouter(prefix="/projects", tags=["projects"])


@router.get("/bluecarbon")
def bluecarbon_projects(
    db: Session = Depends(get_db),
    _: models.User = Depends(get_current_user),
):
    return bc_projects.build_projects(db, taskbot.local_today())
