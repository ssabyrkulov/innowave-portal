"""Проекты Blue Carbon: объекты, этапы и деньги для диаграммы Ганта."""

from datetime import date, datetime

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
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


class MarkIn(BaseModel):
    name: str
    delivery: str | None = None        # done | None
    delivered_on: date | None = None
    install: str | None = None         # done | progress | not_needed | None
    installed_on: date | None = None
    note: str | None = None


@router.put("/bluecarbon/mark")
def set_mark(
    body: MarkIn,
    db: Session = Depends(get_db),
    user: models.User = Depends(get_current_user),
):
    """Ручная отметка по проекту: поставлено, установлено, монтаж не нужен.
    Пустые поля возвращают проект к тому, что показывает 1С."""
    if body.delivery not in (None, "done"):
        raise HTTPException(400, "delivery: done или пусто")
    if body.install not in (None, "done", "progress", "not_needed"):
        raise HTTPException(400, "install: done, progress, not_needed или пусто")
    m = (db.query(models.BCProjectMark)
         .filter(models.BCProjectMark.name == body.name).first())
    if m is None:
        m = models.BCProjectMark(name=body.name)
        db.add(m)
    m.delivery, m.delivered_on = body.delivery, body.delivered_on
    m.install, m.installed_on = body.install, body.installed_on
    m.note = (body.note or "").strip() or None
    m.updated_by = user.full_name
    m.updated_at = datetime.utcnow()
    db.commit()
    return {"ok": True}
