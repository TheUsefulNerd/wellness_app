import logging
from typing import Optional
from plyer import notification
from datetime import datetime
from flask import current_app
from extensions import db
from models import WellnessNotification

logger = logging.getLogger(__name__)

class NotificationService:
    """Service for sending desktop notifications"""
    
    def __init__(self):
        self.app_name = "Bilge Wellness Tracker"
        self.icon_path = None  # Could add an icon path here
    
    def send_wellness_notification(self, message: str, notification_type: str = "reminder", 
                                 trigger_condition: Optional[str] = None) -> bool:
        """Send a wellness notification to the user"""
        try:
            # Send desktop notification
            notification.notify(
                title=self.app_name,
                message=message,
                timeout=10,  # Show for 10 seconds
                # app_icon=self.icon_path,  # Could add icon
            )
            
            # Log notification in database
            try:
                if current_app:
                    wellness_notification = WellnessNotification(
                        notification_type=notification_type,
                        message=message,
                        trigger_condition=trigger_condition
                    )
                    db.session.add(wellness_notification)
                    db.session.commit()
            except Exception as db_error:
                logger.warning(f"Failed to log notification to database: {db_error}")
                # Continue - notification was still sent to desktop
            
            logger.info(f"Sent notification: {message}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to send notification: {e}")
            return False
    
    def send_break_reminder(self, activity_duration: int, category: str) -> bool:
        """Send a break reminder notification"""
        hours = activity_duration / 3600
        
        if category.lower() == "work" and hours >= 2:
            message = f"You've been working for {hours:.1f} hours. Time for a well-deserved break!"
        elif category.lower() == "gaming" and hours >= 3:
            message = f"Epic gaming session of {hours:.1f} hours! How about stretching those fingers?"
        elif hours >= 4:
            message = f"You've been at the computer for {hours:.1f} hours. Your eyes and body will thank you for a break!"
        else:
            return False  # Don't send notification if duration not long enough
        
        return self.send_wellness_notification(
            message=message,
            notification_type="break_reminder",
            trigger_condition=f"{category}_{activity_duration}s"
        )
    
    def send_daily_summary_notification(self, total_screen_time: int) -> bool:
        """Send a daily summary notification"""
        hours = total_screen_time / 3600
        
        if hours > 8:
            message = f"Today's screen time: {hours:.1f} hours. You've been productive! Remember self-care is important too."
        elif hours > 6:
            message = f"Today's screen time: {hours:.1f} hours. Nice balance between digital and offline time!"
        elif hours > 4:
            message = f"Today's screen time: {hours:.1f} hours. Great moderation - you're taking good care of your digital wellness!"
        else:
            message = f"Light screen day with {hours:.1f} hours. Perfect for your digital health!"
        
        return self.send_wellness_notification(
            message=message,
            notification_type="daily_summary",
            trigger_condition=f"daily_total_{total_screen_time}s"
        )
    
    def send_overwork_alert(self, work_duration: int) -> bool:
        """Send an alert for potential overwork"""
        hours = work_duration / 3600
        
        if hours >= 6:
            message = f"You've been working for {hours:.1f} hours today. Remember: your well-being matters more than any deadline."
            return self.send_wellness_notification(
                message=message,
                notification_type="overwork_alert",
                trigger_condition=f"work_{work_duration}s"
            )
        
        return False
    
    def get_recent_notifications(self, limit: int = 10) -> list:
        """Get recent notifications from database"""
        try:
            notifications = WellnessNotification.query.order_by(
                WellnessNotification.sent_at.desc()
            ).limit(limit).all()
            
            return [{
                'id': n.id,
                'type': n.notification_type,
                'message': n.message,
                'sent_at': n.sent_at.isoformat(),
                'acknowledged': n.acknowledged
            } for n in notifications]
        except Exception as e:
            logger.error(f"Error getting recent notifications: {e}")
            return []
    
    def acknowledge_notification(self, notification_id: int) -> bool:
        """Mark a notification as acknowledged"""
        try:
            notification = WellnessNotification.query.get(notification_id)
            if notification:
                notification.acknowledged = True
                db.session.commit()
                return True
            return False
        except Exception as e:
            logger.error(f"Error acknowledging notification: {e}")
            return False