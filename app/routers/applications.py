from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import JobApplication, User
from ..schemas import ApplicationCreate, ApplicationOut, ApplicationUpdate, Status
from ..security import get_current_user

router = APIRouter(prefix="/applications", tags=["applications"])


def _get_owned(app_id: int, user: User, db: Session) -> JobApplication:
    """Per-user data isolation: only return the record if it belongs to the caller."""
    item = db.query(JobApplication).filter(
        JobApplication.id == app_id, JobApplication.user_id == user.id).first()
    if not item:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Application not found")
    return item


@router.post("", response_model=ApplicationOut, status_code=status.HTTP_201_CREATED)
def create(data: ApplicationCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    payload = data.model_dump(exclude_none=True)
    item = JobApplication(**payload, user_id=user.id)
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


@router.get("", response_model=list[ApplicationOut])
def list_all(status_filter: Status | None = None, q: str | None = None,
             user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    query = db.query(JobApplication).filter(JobApplication.user_id == user.id)
    if status_filter:
        query = query.filter(JobApplication.status == status_filter.value)
    if q:
        like = f"%{q}%"
        query = query.filter(JobApplication.company.ilike(like) | JobApplication.role.ilike(like))
    return query.order_by(JobApplication.applied_on.desc()).all()


@router.get("/stats")
def stats(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = (db.query(JobApplication.status, func.count(JobApplication.id))
            .filter(JobApplication.user_id == user.id)
            .group_by(JobApplication.status).all())
    result = {s.value: 0 for s in Status}
    result.update({s: c for s, c in rows})
    return result


@router.get("/{app_id}", response_model=ApplicationOut)
def get_one(app_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return _get_owned(app_id, user, db)


@router.put("/{app_id}", response_model=ApplicationOut)
def update(app_id: int, data: ApplicationUpdate, user: User = Depends(get_current_user),
           db: Session = Depends(get_db)):
    item = _get_owned(app_id, user, db)
    for key, value in data.model_dump(exclude_unset=True).items():
        setattr(item, key, value.value if isinstance(value, Status) else value)
    db.commit()
    db.refresh(item)
    return item


@router.delete("/{app_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete(app_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    db.delete(_get_owned(app_id, user, db))
    db.commit()
