
from datetime import datetime
from extensions import db

class ActivitySession(db.Model):
    """Stores individual activity sessions"""
    __tablename__ = "activity_sessions"

    id = db.Column(db.Integer, primary_key=True)
    application_name = db.Column(db.String(255), nullable=False)
    window_title = db.Column(db.Text)
    start_time = db.Column(db.DateTime, nullable=False)
    end_time = db.Column(db.DateTime)
    duration_seconds = db.Column(db.Integer, default=0)
    category = db.Column(db.String(50))
    ai_analysis = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f'<ActivitySession {self.application_name}: {self.duration_seconds}s>'


class DailySummary(db.Model):
    """Stores daily activity summaries"""
    __tablename__ = "daily_summaries"

    id = db.Column(db.Integer, primary_key=True)
    date = db.Column(db.Date, nullable=False, unique=True)
    total_screen_time = db.Column(db.Integer, default=0)
    work_time = db.Column(db.Integer, default=0)
    gaming_time = db.Column(db.Integer, default=0)
    browsing_time = db.Column(db.Integer, default=0)
    communication_time = db.Column(db.Integer, default=0)
    other_time = db.Column(db.Integer, default=0)
    wellness_score = db.Column(db.Float, default=0.0)
    ai_insights = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f'<DailySummary {self.date}: {self.wellness_score}>'


class WellnessNotification(db.Model):
    """Stores wellness notifications sent to user"""
    __tablename__ = "wellness_notifications"

    id = db.Column(db.Integer, primary_key=True)
    notification_type = db.Column(db.String(50), nullable=False)
    message = db.Column(db.Text, nullable=False)
    trigger_condition = db.Column(db.String(255))
    sent_at = db.Column(db.DateTime, default=datetime.utcnow)
    acknowledged = db.Column(db.Boolean, default=False)

    def __repr__(self):
        return f'<WellnessNotification {self.notification_type}: {self.acknowledged}>'


class UserSettings(db.Model):
    """Stores user preferences and settings"""
    __tablename__ = "user_settings"

    id = db.Column(db.Integer, primary_key=True)
    setting_key = db.Column(db.String(100), nullable=False, unique=True)
    setting_value = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def __repr__(self):
        return f'<UserSettings {self.setting_key}: {self.setting_value}>'