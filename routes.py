from flask import Blueprint, render_template, request, jsonify, redirect, url_for, flash, current_app
from datetime import datetime, date, timedelta
from sqlalchemy import func
from extensions import db
from models import ActivitySession, DailySummary, WellnessNotification, UserSettings

routes = Blueprint("routes", __name__)

# Initialize services lazily to avoid circular imports
_notification_service = None
_llama_client = None

def get_notification_service():
    global _notification_service
    if _notification_service is None:
        from notification_service import NotificationService
        _notification_service = NotificationService()
    return _notification_service

def get_llama_client():
    global _llama_client
    if _llama_client is None:
        from llama_client import LlamaClient
        _llama_client = LlamaClient()
    return _llama_client

@routes.route('/')
def dashboard():
    """Main dashboard view"""
    try:
        today = date.today()

        # Get today's summary
        today_summary = DailySummary.query.filter_by(date=today).first()

        # Get recent activity sessions
        recent_sessions = ActivitySession.query.filter(
            func.date(ActivitySession.start_time) == today,
            ActivitySession.duration_seconds.isnot(None)
        ).order_by(ActivitySession.start_time.desc()).limit(10).all()

        # Get recent notifications
        notification_service = get_notification_service()
        recent_notifications = notification_service.get_recent_notifications(5)

        # Calculate basic stats if no summary exists yet
        if not today_summary:
            total_time = sum(s.duration_seconds for s in recent_sessions)
            today_summary = {
                'total_screen_time': total_time,
                'work_time': sum(s.duration_seconds for s in recent_sessions if s.category == 'Work'),
                'gaming_time': sum(s.duration_seconds for s in recent_sessions if s.category == 'Gaming'),
                'browsing_time': sum(s.duration_seconds for s in recent_sessions if s.category == 'Browsing'),
                'communication_time': sum(s.duration_seconds for s in recent_sessions if s.category == 'Communication'),
                'wellness_score': 75.0,
                'ai_insights': "Your daily summary will be available soon!"
            }

        # Check Llama status
        llama_client = get_llama_client()
        ollama_status = "Available" if llama_client.is_available() else "Unavailable"

        return render_template(
            'dashboard.html',
            today_summary=today_summary,
            recent_sessions=recent_sessions,
            recent_notifications=recent_notifications,
            ollama_status=ollama_status
        )

    except Exception as e:
        current_app.logger.error(f"Error loading dashboard: {e}")
        flash("Error loading dashboard data", "error")
        return render_template(
            'dashboard.html',
            today_summary=None,
            recent_sessions=[],
            recent_notifications=[],
            ollama_status="Error"
        )


@routes.route('/api/daily-stats')
def api_daily_stats():
    """API endpoint for daily statistics"""
    try:
        end_date = date.today()
        start_date = end_date - timedelta(days=7)

        summaries = DailySummary.query.filter(
            DailySummary.date >= start_date,
            DailySummary.date <= end_date
        ).order_by(DailySummary.date).all()

        data = []
        for summary in summaries:
            data.append({
                'date': summary.date.isoformat(),
                'total_screen_time': summary.total_screen_time,
                'work_time': summary.work_time,
                'gaming_time': summary.gaming_time,
                'browsing_time': summary.browsing_time,
                'communication_time': summary.communication_time,
                'other_time': summary.other_time,
                'wellness_score': summary.wellness_score
            })

        return jsonify({'status': 'success', 'data': data})

    except Exception as e:
        current_app.logger.error(f"Error getting daily stats: {e}")
        return jsonify({'status': 'error', 'message': str(e)})


@routes.route('/api/category-breakdown')
def api_category_breakdown():
    """API endpoint for today's category breakdown"""
    try:
        today = date.today()
        sessions = ActivitySession.query.filter(
            func.date(ActivitySession.start_time) == today,
            ActivitySession.duration_seconds.isnot(None)
        ).all()

        categories = {}
        for session in sessions:
            category = session.category or 'Other'
            categories[category] = categories.get(category, 0) + session.duration_seconds

        data = []
        colors = {
            'Work': '#0d6efd',
            'Gaming': '#dc3545',
            'Browsing': '#20c997',
            'Communication': '#ffc107',
            'Other': '#6c757d'
        }

        for category, duration in categories.items():
            data.append({
                'label': category,
                'value': duration,
                'color': colors.get(category, '#6c757d')
            })

        return jsonify({'status': 'success', 'data': data})

    except Exception as e:
        current_app.logger.error(f"Error getting category breakdown: {e}")
        return jsonify({'status': 'error', 'message': str(e)})


@routes.route('/settings')
def settings():
    """Settings page"""
    try:
        settings_data = {}
        settings_keys = [
            'break_reminder_interval',
            'daily_summary_time',
            'notification_enabled',
            'ollama_model'
        ]

        for key in settings_keys:
            setting = UserSettings.query.filter_by(setting_key=key).first()
            settings_data[key] = setting.setting_value if setting else get_default_setting(key)

        return render_template('settings.html', settings=settings_data)

    except Exception as e:
        current_app.logger.error(f"Error loading settings: {e}")
        flash("Error loading settings", "error")
        return render_template('settings.html', settings={})


@routes.route('/settings', methods=['POST'])
def update_settings():
    """Update user settings"""
    try:
        form_data = request.form.to_dict()

        for key, value in form_data.items():
            setting = UserSettings.query.filter_by(setting_key=key).first()
            if setting:
                setting.setting_value = value
                setting.updated_at = datetime.utcnow()
            else:
                setting = UserSettings(setting_key=key, setting_value=value)
                db.session.add(setting)

        db.session.commit()
        flash("Settings updated successfully!", "success")

    except Exception as e:
        current_app.logger.error(f"Error updating settings: {e}")
        flash("Error updating settings", "error")

    return redirect(url_for('routes.settings'))


@routes.route('/api/acknowledge-notification/<int:notification_id>', methods=['POST'])
def acknowledge_notification(notification_id):
    """Mark a notification as acknowledged"""
    try:
        notification_service = get_notification_service()
        success = notification_service.acknowledge_notification(notification_id)
        if success:
            return jsonify({'status': 'success'})
        else:
            return jsonify({'status': 'error', 'message': 'Notification not found'})

    except Exception as e:
        current_app.logger.error(f"Error acknowledging notification: {e}")
        return jsonify({'status': 'error', 'message': str(e)})


@routes.route('/api/test-notification', methods=['POST'])
def test_notification():
    """Send a test notification"""
    try:
        notification_service = get_notification_service()
        success = notification_service.send_wellness_notification(
            message="This is a test notification from Bilge Wellness Tracker!",
            notification_type="test"
        )

        if success:
            return jsonify({'status': 'success', 'message': 'Test notification sent!'})
        else:
            return jsonify({'status': 'error', 'message': 'Failed to send notification'})

    except Exception as e:
        current_app.logger.error(f"Error sending test notification: {e}")
        return jsonify({'status': 'error', 'message': str(e)})


@routes.route('/api/status')
def api_status():
    """API endpoint for application status"""
    try:
        return jsonify({'status': 'active', 'timestamp': datetime.now().isoformat()})
    except Exception as e:
        current_app.logger.error(f"Error getting status: {e}")
        return jsonify({'status': 'error', 'message': str(e)})


@routes.route('/api/ollama-status')
def api_ollama_status():
    """API endpoint for Ollama status"""
    try:
        llama_client = get_llama_client()
        available = llama_client.is_available()
        return jsonify({'available': available})
    except Exception as e:
        current_app.logger.error(f"Error checking Ollama status: {e}")
        return jsonify({'available': False, 'error': str(e)})


@routes.route('/history')
def history():
    """Activity history page"""
    try:
        days = request.args.get('days', 7, type=int)
        end_date = date.today()
        start_date = end_date - timedelta(days=days)

        sessions = ActivitySession.query.filter(
            func.date(ActivitySession.start_time) >= start_date,
            func.date(ActivitySession.start_time) <= end_date,
            ActivitySession.duration_seconds.isnot(None)
        ).order_by(ActivitySession.start_time.desc()).limit(100).all()

        summaries = DailySummary.query.filter(
            DailySummary.date >= start_date,
            DailySummary.date <= end_date
        ).order_by(DailySummary.date.desc()).all()

        return render_template(
            'history.html',
            sessions=sessions,
            summaries=summaries,
            days=days
        )

    except Exception as e:
        current_app.logger.error(f"Error loading history: {e}")
        flash("Error loading activity history", "error")
        return render_template('history.html', sessions=[], summaries=[], days=7)


def get_default_setting(key: str) -> str:
    """Get default value for a setting"""
    defaults = {
        'break_reminder_interval': '7200',  # 2 hours
        'daily_summary_time': '18',         # 6 PM
        'notification_enabled': 'true',
        'ollama_model': 'llama2'
    }
    return defaults.get(key, '')


# Error handlers
@routes.app_errorhandler(404)
def not_found(error):
    return render_template('404.html'), 404


@routes.app_errorhandler(500)
def internal_error(error):
    db.session.rollback()
    current_app.logger.error(f"Internal error: {error}")
    return render_template('500.html'), 500