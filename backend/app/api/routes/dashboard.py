from collections import Counter
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.models.models import Application, CalendarEvent, StudyProgress, User
from app.api.deps import get_current_user

router = APIRouter(prefix="/dashboard", tags=["Dashboard & Analytics"])


@router.get("")
def get_dashboard(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    apps = db.query(Application).filter(Application.user_id == current_user.id).all()
    counts = Counter(a.status for a in apps)
    total = len(apps)
    submitted = total - counts.get("interested", 0) - counts.get("saved", 0)
    interviews = counts.get("interviewing", 0)
    offers = counts.get("offer", 0)
    conversion_rate = round((interviews / submitted) * 100, 1) if submitted > 0 else 0.0

    upcoming_events = (
        db.query(CalendarEvent)
        .filter(CalendarEvent.user_id == current_user.id)
        .order_by(CalendarEvent.start_time.asc())
        .limit(5)
        .all()
    )
    completed_lessons = (
        db.query(StudyProgress)
        .filter(StudyProgress.user_id == current_user.id, StudyProgress.completed == True)
        .count()
    )
    return {
        "totals": {
            "total_applications": total,
            "saved": counts.get("saved", 0),
            "applied": counts.get("applied", 0),
            "interviews": interviews,
            "offers": offers,
            "rejected": counts.get("rejected", 0),
            "pending": counts.get("applied", 0) + counts.get("assessment", 0),
            "interview_conversion_rate": conversion_rate,
            "completed_lessons": completed_lessons,
        },
        "status_distribution": dict(counts),
        "upcoming_events": [
            {"id": e.id, "title": e.title, "event_type": e.event_type, "start_time": e.start_time.isoformat()}
            for e in upcoming_events
        ],
    }
