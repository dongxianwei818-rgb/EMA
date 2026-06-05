"""Reserved multimodal analysis modules."""

from sqlalchemy.orm import Session

from app.models import BehaviorFeature, TextFeature, VideoFeature, VoiceFeature


def enqueue_text_analysis(db: Session, user_id: int, submission_id: int | None = None) -> TextFeature:
    row = TextFeature(user_id=user_id, submission_id=submission_id, status="pending")
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def enqueue_voice_analysis(db: Session, user_id: int, submission_id: int | None = None) -> VoiceFeature:
    row = VoiceFeature(user_id=user_id, submission_id=submission_id, status="pending")
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def enqueue_video_analysis(db: Session, user_id: int, submission_id: int | None = None) -> VideoFeature:
    row = VideoFeature(user_id=user_id, submission_id=submission_id, status="pending")
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def enqueue_behavior_analysis(db: Session, user_id: int) -> BehaviorFeature:
    row = BehaviorFeature(user_id=user_id, status="pending")
    db.add(row)
    db.commit()
    db.refresh(row)
    return row
