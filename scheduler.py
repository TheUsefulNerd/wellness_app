import threading
import time
import logging
from datetime import datetime, date, timedelta
from typing import Optional
from extensions import db
from models import ActivitySession, DailySummary, UserSettings
from activity_tracker import ActivityTracker  
from llama_client import LlamaClient
from notification_service import NotificationService

logger = logging.getLogger(__name__)

class ActivityScheduler:
    """Background scheduler for activity tracking and wellness notifications"""
    
    def __init__(self, app_instance):
        self.app = app_instance  # Store Flask app instance
        self.tracker = ActivityTracker()
        self.llama_client = LlamaClient()
        self.notifications = NotificationService()
        self.running = False
        
        # Tracking state
        self.current_session = None
        self.last_activity_check = None
        self.last_break_reminder = {}
        
        # Default settings
        self.check_interval = 30  # seconds
        self.break_reminder_interval = 7200  # 2 hours
        self.daily_summary_hour = 18  # 6 PM
        
    def start(self):
        """Start the background activity tracking"""
        if self.running:
            return
        
        self.running = True
        logger.info("Starting activity scheduler...")
        
        # Log AI model status
        if self.llama_client.is_available():
            logger.info("AI model loaded and ready for activity categorization")
        else:
            logger.warning("AI model unavailable - using fallback categorization")
        
        # Start the main tracking loop
        tracking_thread = threading.Thread(target=self._tracking_loop, daemon=True)
        tracking_thread.start()
        
        # Start the daily summary thread
        summary_thread = threading.Thread(target=self._daily_summary_loop, daemon=True)
        summary_thread.start()
    
    def stop(self):
        """Stop the background tracking"""
        self.running = False
        self._end_current_session()
        logger.info("Activity scheduler stopped")
    
    def _tracking_loop(self):
        """Main tracking loop that runs continuously"""
        while self.running:
            try:
                self._check_activity()
                time.sleep(self.check_interval)
            except Exception as e:
                logger.error(f"Error in tracking loop: {e}")
                time.sleep(self.check_interval)
    
    def _check_activity(self):
        """Check current activity and update session if needed"""
        window_info = self.tracker.get_active_window_info()
        
        if not window_info:
            # No active window detected, system might be idle
            if self.current_session:
                self._end_current_session()
            return
        
        app_name = window_info.get("application", "Unknown")
        window_title = window_info.get("title", "")
        
        # Check if we need to start a new session or continue current one
        if self._should_start_new_session(app_name, window_title):
            if self.current_session:
                self._end_current_session()
            self._start_new_session(app_name, window_title)
        else:
            # Continue current session
            self._update_current_session()
        
        # Check for wellness notifications
        self._check_wellness_notifications()
    
    def _should_start_new_session(self, app_name: str, window_title: str) -> bool:
        """Determine if we should start a new activity session"""
        if not self.current_session:
            return True
        
        # Start new session if app changed
        if self.current_session.get("app_name") != app_name:
            return True
        
        # Start new session if idle for too long (no updates in 5 minutes)
        last_update = self.current_session.get("last_update")
        if last_update and (datetime.now() - last_update).seconds > 300:
            return True
        
        return False
    
    def _start_new_session(self, app_name: str, window_title: str):
        """Start tracking a new activity session"""
        now = datetime.now()
        
        # Get AI categorization
        category = self.llama_client.categorize_activity(app_name, window_title)
        
        with self.app.app_context():
            session = ActivitySession(
                application_name=app_name,
                window_title=window_title,
                start_time=now,
                category=category
            )
            db.session.add(session)
            db.session.commit()
            
            self.current_session = {
                "id": session.id,
                "app_name": app_name,
                "window_title": window_title,
                "start_time": now,
                "last_update": now,
                "category": category
            }
        
        logger.debug(f"Started new session: {app_name} ({category})")
    
    def _update_current_session(self):
        """Update the current session's last activity time"""
        if self.current_session:
            self.current_session["last_update"] = datetime.now()
    
    def _end_current_session(self):
        """End the current activity session"""
        if not self.current_session:
            return
        
        end_time = datetime.now()
        session_id = self.current_session["id"]
        start_time = self.current_session["start_time"]
        duration = int((end_time - start_time).total_seconds())
        
        with self.app.app_context():
            session = ActivitySession.query.get(session_id)
            if session:
                session.end_time = end_time
                session.duration_seconds = duration
                db.session.commit()
        
        logger.debug(f"Ended session: {self.current_session['app_name']} ({duration}s)")
        self.current_session = None
    
    def _check_wellness_notifications(self):
        """Check if we should send any wellness notifications"""
        if not self.current_session:
            return
        
        category = self.current_session["category"]
        start_time = self.current_session["start_time"]
        duration = int((datetime.now() - start_time).total_seconds())
        
        # Check for break reminders
        last_reminder = self.last_break_reminder.get(category, 0)
        if duration > self.break_reminder_interval and duration - last_reminder > self.break_reminder_interval:
            if self.notifications.send_break_reminder(duration, category):
                self.last_break_reminder[category] = duration
        
        # Check for overwork alerts (work category only)
        if category == "Work" and duration > 21600:  # 6 hours
            with self.app.app_context():
                today = date.today()
                daily_work = db.session.query(db.func.sum(ActivitySession.duration_seconds)).filter(
                    db.func.date(ActivitySession.start_time) == today,
                    ActivitySession.category == "Work"
                ).scalar() or 0
                
                if daily_work > 21600:  # 6+ hours of work today
                    self.notifications.send_overwork_alert(daily_work)
    
    def _daily_summary_loop(self):
        """Loop for generating daily summaries"""
        while self.running:
            try:
                now = datetime.now()
                if now.hour == self.daily_summary_hour and now.minute < 5:  # Within 5 minutes of summary hour
                    self._generate_daily_summary()
                    time.sleep(3600)  # Sleep for an hour to avoid duplicate summaries
                else:
                    time.sleep(300)  # Check every 5 minutes
            except Exception as e:
                logger.error(f"Error in daily summary loop: {e}")
                time.sleep(300)
    
    def _generate_daily_summary(self):
        """Generate and store daily activity summary"""
        today = date.today()
        
        with self.app.app_context():
            # Check if summary already exists
            existing_summary = DailySummary.query.filter_by(date=today).first()
            if existing_summary:
                return
            
            # Calculate daily statistics
            today_sessions = ActivitySession.query.filter(
                db.func.date(ActivitySession.start_time) == today,
                ActivitySession.duration_seconds.isnot(None)
            ).all()
            
            total_screen_time = sum(s.duration_seconds for s in today_sessions)
            
            # Categorize time
            work_time = sum(s.duration_seconds for s in today_sessions if s.category == "Work")
            gaming_time = sum(s.duration_seconds for s in today_sessions if s.category == "Gaming")
            browsing_time = sum(s.duration_seconds for s in today_sessions if s.category == "Browsing")
            communication_time = sum(s.duration_seconds for s in today_sessions if s.category == "Communication")
            other_time = sum(s.duration_seconds for s in today_sessions if s.category == "Other")
            
            # Generate AI insights
            stats = {
                "total_screen_time": total_screen_time,
                "work_time": work_time,
                "gaming_time": gaming_time,
                "browsing_time": browsing_time,
                "communication_time": communication_time,
                "other_time": other_time
            }
            
            ai_insights = self.llama_client.generate_wellness_insight(stats)
            wellness_score = self._calculate_wellness_score(stats)
            
            # Create daily summary
            summary = DailySummary(
                date=today,
                total_screen_time=total_screen_time,
                work_time=work_time,
                gaming_time=gaming_time,
                browsing_time=browsing_time,
                communication_time=communication_time,
                other_time=other_time,
                wellness_score=wellness_score,
                ai_insights=ai_insights
            )
            
            db.session.add(summary)
            db.session.commit()
            
            # Send daily summary notification
            self.notifications.send_daily_summary_notification(total_screen_time)
            
            logger.info(f"Generated daily summary for {today}")
    
    def _calculate_wellness_score(self, stats: dict) -> float:
        """Calculate a simple wellness score (0-100)"""
        total_hours = stats["total_screen_time"] / 3600
        work_hours = stats["work_time"] / 3600
        
        score = 100.0
        
        # Penalize excessive screen time
        if total_hours > 12:
            score -= 30
        elif total_hours > 10:
            score -= 20
        elif total_hours > 8:
            score -= 10
        
        # Penalize excessive work time
        if work_hours > 10:
            score -= 20
        elif work_hours > 8:
            score -= 10
        
        # Bonus for moderate usage
        if 4 <= total_hours <= 6:
            score += 10
        
        return max(0.0, min(100.0, score))
    
    def get_user_setting(self, key: str, default_value: Optional[str] = None) -> Optional[str]:
        """Get user setting from database"""
        try:
            with self.app.app_context():
                setting = UserSettings.query.filter_by(setting_key=key).first()
                return setting.setting_value if setting else default_value
        except Exception as e:
            logger.error(f"Error getting user setting {key}: {e}")
            return default_value