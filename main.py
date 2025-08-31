import threading
import time
import logging
import sys
from app import create_app

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)]
)

# Suppress verbose logs
logging.getLogger("llama_cpp").setLevel(logging.WARNING)
logging.getLogger("llama_cpp.llama_cpp").setLevel(logging.WARNING)
logging.getLogger("urllib3").setLevel(logging.WARNING)
logging.getLogger("requests").setLevel(logging.WARNING)

# App loggers
logging.getLogger("__main__").setLevel(logging.INFO)
logging.getLogger("scheduler").setLevel(logging.INFO)
logging.getLogger("llama_client").setLevel(logging.INFO)
logging.getLogger("activity_tracker").setLevel(logging.INFO)
logging.getLogger("notification_service").setLevel(logging.INFO)
logging.getLogger("routes").setLevel(logging.INFO)

logger = logging.getLogger(__name__)

# Global variable to hold the scheduler
scheduler_instance = None

def start_background_services(app_instance):
    """Start the background activity tracking services"""
    global scheduler_instance
    try:
        # Import scheduler only after app is created to avoid circular imports
        from scheduler import ActivityScheduler

        # Pass the app instance to scheduler
        scheduler_instance = ActivityScheduler(app_instance)
        scheduler_instance.start()
        logger.info("✅ Background activity tracking started successfully")
    except Exception as e:
        logger.error(f"❌ Failed to start background services: {e}")


if __name__ == "__main__":
    print("=" * 60)
    print("🚀 Starting Bilge Wellness Tracker")
    print("=" * 60)

    # Create app instance
    app = create_app()

    # Start background services with app instance
    background_thread = threading.Thread(target=start_background_services, args=(app,), daemon=True)
    background_thread.start()

    time.sleep(2)

    print("\n🌐 Flask Application Details:")
    print("   • URL: http://localhost:5000")
    print("   • URL: http://127.0.0.1:5000")
    print("   • Environment: Development")
    print("=" * 60)

    try:
        # Run Flask
        app.run(host="0.0.0.0", port=5000, debug=False, threaded=True, use_reloader=False)
    except KeyboardInterrupt:
        logger.info("🛑 Application shutdown requested")
        if scheduler_instance:
            scheduler_instance.stop()
    except Exception as e:
        logger.error(f"❌ Application error: {e}")
    finally:
        print("\n👋 Bilge Wellness Tracker stopped")