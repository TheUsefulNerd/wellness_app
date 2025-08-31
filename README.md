# Bilge Wellness Tracker

A privacy-first, local-first AI wellness companion designed to help people build a healthier relationship with their computer use.

## Features

- **Activity Tracking**: Monitors active applications and time spent locally on your device
- **AI Categorization**: Uses local LLM (Ollama) to classify usage into categories (Work, Gaming, Browsing, Communication)
- **Wellness Coaching**: Provides context-aware, human-friendly notifications and break reminders
- **Privacy First**: All processing runs locally, ensuring sensitive usage data never leaves your machine
- **Web Dashboard**: Beautiful dark-themed interface with charts and activity breakdown
- **Configurable Settings**: Customize notification preferences and AI model selection

## Setup

1. **Install Python dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

2. **Set environment variables** (optional):
   ```bash
   export DATABASE_URL=" - "
   export SESSION_SECRET="your-secret-key"
   ```
3. **Download and place this model in llama_model folder**:
```bash
   https://huggingface.co/bartowski/Llama-3.2-1B-Instruct-GGUF/blob/main/Llama-3.2-1B-Instruct-Q5_K_M.gguf
   ```


4. **Run the application**:
   ```bash
   python main.py
   ```

5. **Access the dashboard**:
   Open your browser to `http://localhost:5000`

## File Structure

- `main.py` - Application entry point with background services
- `app.py` - Flask application setup and configuration
- `extensions.py` - Database initiate
- `models.py` - Database models for activity sessions, summaries, notifications
- `routes.py` - Web routes and API endpoints
- `activity_tracker.py` - Cross-platform activity tracking service
- `llama_client.py` - Local LLM integration for AI features
- `notification_service.py` - Desktop notification system
- `scheduler.py` - Background scheduler for tracking and wellness notifications
- `templates/` - HTML templates for the web interface
- `static/` - CSS and JavaScript assets

## Usage

The application runs quietly in the background, tracking your computer activity and providing gentle wellness reminders. Use the web dashboard to:

- View daily activity breakdown and wellness scores
- Review historical usage patterns
- Configure notification preferences
- Customize AI model settings

## Privacy

All your data stays on your device. No information is ever sent to external servers. The application only tracks:
- Active application names
- Window titles (for categorization)
- Usage duration
- AI-generated activity categories

It does NOT track:
- Actual content you're viewing or typing
- Passwords or sensitive information
- Screenshots or screen recordings
- Network activity or browsing history