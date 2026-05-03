import json

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps_user import get_current_user
from app.core.config import settings
from app.core.database import get_db
from app.models.user import User
from app.schemas.plan import LearningScenesIn, PlanIn, PlanOut

router = APIRouter(prefix="/plan", tags=["plan"])

DEFAULT_STUDY_DAYS = [1, 2, 3, 4, 5]


def _available_learning_scenes() -> list[str]:
    return [x.strip() for x in settings.learning_scene_options.split(",") if x.strip()]


def _parse_study_days(user: User) -> list[int]:
    raw = user.study_days_json
    if not raw:
        return list(DEFAULT_STUDY_DAYS)
    try:
        data = json.loads(raw)
        if isinstance(data, list) and data:
            return [int(x) for x in data]
    except (TypeError, ValueError, json.JSONDecodeError):
        pass
    return list(DEFAULT_STUDY_DAYS)


def _parse_user_learning_scenes(user: User, options: list[str]) -> list[str]:
    raw = user.learning_scenes_json
    if not raw:
        return []
    opt_set = set(options)
    try:
        data = json.loads(raw)
        if not isinstance(data, list):
            return []
        out: list[str] = []
        for x in data:
            t = str(x).strip()
            if t and t in opt_set and t not in out:
                out.append(t)
        return out
    except (TypeError, ValueError, json.JSONDecodeError):
        return []


def _validate_learning_scenes(selection: list[str], options: list[str]) -> list[str]:
    if not options:
        raise HTTPException(
            status_code=503,
            detail="管理员未配置学习场景选项（learning_scene_options）",
        )
    opt_set = set(options)
    seen: list[str] = []
    for s in selection:
        t = str(s).strip()
        if not t:
            continue
        if t not in opt_set:
            raise HTTPException(status_code=400, detail=f"无效的学习场景：{t}")
        if t not in seen:
            seen.append(t)
    if len(seen) < 1 or len(seen) > 3:
        raise HTTPException(status_code=400, detail="请选择 1～3 个学习场景")
    return seen


def _plan_out(user: User) -> PlanOut:
    minutes = user.daily_minutes
    study_days = _parse_study_days(user)
    pref: list[str] = []
    raw_pref = user.preferred_categories_json
    if raw_pref:
        try:
            data = json.loads(raw_pref)
            if isinstance(data, list):
                pref = [str(x).strip() for x in data if str(x).strip()]
        except (TypeError, ValueError, json.JSONDecodeError):
            pass
    avail = _available_learning_scenes()
    scenes = _parse_user_learning_scenes(user, avail)
    return PlanOut(
        user_id=user.id,
        daily_minutes=minutes,
        estimated_new_words=round(minutes * 0.65),
        estimated_review_words=round(minutes * 0.70),
        study_days=study_days,
        preferred_categories=pref,
        available_learning_scenes=avail,
        learning_scenes=scenes,
    )


@router.get("", response_model=PlanOut)
def get_plan(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PlanOut:
    db.refresh(user)
    return _plan_out(user)


@router.post("/learning-scenes", response_model=PlanOut)
def save_learning_scenes(
    payload: LearningScenesIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PlanOut:
    db.refresh(user)
    opts = _available_learning_scenes()
    normalized = _validate_learning_scenes(list(payload.learning_scenes), opts)
    user.learning_scenes_json = json.dumps(normalized, ensure_ascii=False)
    db.commit()
    db.refresh(user)
    return _plan_out(user)


@router.post("", response_model=PlanOut)
def save_plan(
    payload: PlanIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PlanOut:
    db.refresh(user)
    user.daily_minutes = payload.daily_minutes
    user.study_days_json = json.dumps(payload.study_days)
    user.preferred_categories_json = json.dumps(payload.preferred_categories or [])
    if payload.learning_scenes is not None:
        opts = _available_learning_scenes()
        normalized = _validate_learning_scenes(list(payload.learning_scenes), opts)
        user.learning_scenes_json = json.dumps(normalized, ensure_ascii=False)
    db.commit()
    db.refresh(user)
    return _plan_out(user)
