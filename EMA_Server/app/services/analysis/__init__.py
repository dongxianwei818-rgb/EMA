"""Multimodal analysis modules."""

from sqlalchemy.orm import Session

from app.models import BehaviorFeature, QuestionsFeature, TextFeature, VideoFeature, VoiceFeature
from app.services.analysis.questions_feature_extractor import QuestionsFeatureExtractor
from app.services.analysis.text_feature_extractor import TextFeatureExtractor
from app.services.analysis.voice_feature_extractor import VoiceFeatureExtractor


def extract_text_features_for_diary(db: Session, diary_id: int) -> TextFeature | None:
    """从指定 ema_diary 记录提取文本特性并写入 text_features。"""
    return TextFeatureExtractor(db).process_diary_by_id(diary_id)


def extract_text_features_from_diary_row(db: Session, diary) -> TextFeature:
    """从 EmaDiary ORM 实例提取文本特性。"""
    return TextFeatureExtractor(db).process_diary(diary)


def extract_questions_features_for_question(db: Session, question_id: int) -> QuestionsFeature | None:
    """从指定 ema_questions 记录提取 EMA 趋势特性并写入 questions_features。"""
    return QuestionsFeatureExtractor(db).process_questionnaire_by_id(question_id)


def extract_questions_features_from_question_row(db: Session, record) -> QuestionsFeature:
    """从 EmaQuestion ORM 实例提取 EMA 趋势特性。"""
    return QuestionsFeatureExtractor(db).process_questionnaire(record)


def extract_voice_features_for_voice(db: Session, voice_id: int) -> VoiceFeature | None:
    """从指定 ema_voice 记录提取语音特性并写入 voice_features。"""
    return VoiceFeatureExtractor(db).process_voice_by_id(voice_id)


def extract_voice_features_from_voice_row(db: Session, voice) -> VoiceFeature:
    """从 EmaVoice ORM 实例提取语音特性。"""
    return VoiceFeatureExtractor(db).process_voice(voice)


def enqueue_text_analysis(
    db: Session,
    user_id: int,
    task_date: str,
    session_id: int = 1,
    submission_id: int | None = None,
) -> TextFeature:
    row = TextFeature(
        user_id=user_id,
        task_date=task_date,
        session_id=session_id,
        submission_id=submission_id,
        status="pending",
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def enqueue_voice_analysis(
    db: Session,
    user_id: int,
    task_date: str,
    session_id: int = 1,
    submission_id: int | None = None,
) -> VoiceFeature:
    row = VoiceFeature(
        user_id=user_id,
        task_date=task_date,
        session_id=session_id,
        submission_id=submission_id,
        status="pending",
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def enqueue_video_analysis(
    db: Session,
    user_id: int,
    task_date: str,
    session_id: int = 1,
    submission_id: int | None = None,
) -> VideoFeature:
    row = VideoFeature(
        user_id=user_id,
        task_date=task_date,
        session_id=session_id,
        submission_id=submission_id,
        status="pending",
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def enqueue_behavior_analysis(
    db: Session,
    user_id: int,
    task_date: str,
    session_id: int = 1,
) -> BehaviorFeature:
    row = BehaviorFeature(
        user_id=user_id,
        task_date=task_date,
        session_id=session_id,
        status="pending",
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def enqueue_questions_analysis(
    db: Session,
    user_id: int,
    task_date: str,
    session_id: int = 1,
    submission_id: int | None = None,
) -> QuestionsFeature:
    row = QuestionsFeature(
        user_id=user_id,
        task_date=task_date,
        session_id=session_id,
        submission_id=submission_id,
        status="pending",
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


__all__ = [
    "TextFeatureExtractor",
    "QuestionsFeatureExtractor",
    "VoiceFeatureExtractor",
    "extract_text_features_for_diary",
    "extract_text_features_from_diary_row",
    "extract_questions_features_for_question",
    "extract_questions_features_from_question_row",
    "extract_voice_features_for_voice",
    "extract_voice_features_from_voice_row",
    "enqueue_text_analysis",
    "enqueue_voice_analysis",
    "enqueue_video_analysis",
    "enqueue_behavior_analysis",
    "enqueue_questions_analysis",
]
