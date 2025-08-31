# llama_client.py
import logging
import os

# Suppress verbose llama-cpp-python logs
logging.getLogger("llama_cpp").setLevel(logging.ERROR)
logging.getLogger("llama_cpp.llama_cpp").setLevel(logging.ERROR)

logger = logging.getLogger(__name__)

class LlamaClient:
    """Lightweight AI client with fallback to rule-based categorization"""
    
    def __init__(self, model_path="llama_model/Llama-3.2-1B-Instruct-Q5_K_M.gguf"):
        self.model = None
        self.available = False
        self.use_ai = False
        
        # Check if user wants to use AI model
        if os.path.exists(model_path) and self._check_system_resources():
            try:
                from llama_cpp import Llama
                
                # Initialize with minimal memory footprint
                self.model = Llama(
                    model_path=model_path,
                    verbose=False,
                    n_ctx=256,      # Very small context window
                    n_threads=1,    # Single thread to minimize memory
                    n_gpu_layers=0, # CPU only
                    use_mmap=True,
                    use_mlock=False,
                    n_batch=8       # Small batch size
                )
                self.available = True
                self.use_ai = True
                logger.info("AI model loaded successfully with reduced memory footprint")
                
            except ImportError:
                logger.warning("llama-cpp-python not installed - using rule-based categorization")
                self.available = True  # Still available for rule-based processing
            except Exception as e:
                logger.warning(f"AI model failed to load (using fallback): {str(e)[:100]}...")
                self.available = True  # Still available for rule-based processing
        else:
            logger.info("Using rule-based categorization (AI model disabled)")
            self.available = True
    
    def _check_system_resources(self):
        """Check if system has enough resources for AI model"""
        try:
            import psutil
            # Check available memory (need at least 1GB free)
            memory = psutil.virtual_memory()
            available_gb = memory.available / (1024**3)
            
            if available_gb < 1.0:
                logger.warning(f"Insufficient memory for AI model ({available_gb:.1f}GB available)")
                return False
            
            return True
        except ImportError:
            return True  # If psutil not available, assume it's okay
    
    def is_available(self):
        return self.available
    
    def categorize_activity(self, app_name, window_title=""):
        """
        Categorize activity using AI if available, otherwise use rule-based approach
        """
        if not self.available:
            logger.debug("Client not available for categorization")
            return "Other"
        
        # Use AI categorization if model is loaded
        if self.use_ai and self.model:
            return self._ai_categorization(app_name, window_title)
        else:
            return self._rule_based_categorization(app_name, window_title)
    
    def _ai_categorization(self, app_name, window_title):
        """Use AI model for categorization"""
        prompt = f"App: {app_name}\nTitle: {window_title}\nCategory (Work/Gaming/Browsing/Communication/Other):"
        
        try:
            response = self.model(
                prompt, 
                max_tokens=5,
                temperature=0.1,
                stop=["\n", " "],
                echo=False
            )
            
            category = response.get("choices", [{}])[0].get("text", "").strip()
            valid_categories = ["Work", "Gaming", "Browsing", "Communication", "Other"]
            
            if category in valid_categories:
                return category
            else:
                logger.debug(f"AI returned invalid category '{category}', using fallback")
                return self._rule_based_categorization(app_name, window_title)
                
        except Exception as e:
            logger.debug(f"AI categorization failed, using fallback: {e}")
            return self._rule_based_categorization(app_name, window_title)
    
    def _rule_based_categorization(self, app_name, window_title=""):
        """Rule-based categorization as fallback"""
        app_lower = app_name.lower()
        title_lower = window_title.lower()
        
        # Work applications and patterns
        work_patterns = [
            'code', 'visual studio', 'pycharm', 'intellij', 'sublime', 'notepad++', 'vim',
            'excel', 'word', 'powerpoint', 'outlook', 'teams', 'slack', 'zoom', 'webex',
            'photoshop', 'illustrator', 'figma', 'postman', 'datagrip', 'sql', 'terminal',
            'cmd', 'powershell', 'git', 'docker', 'kubernetes', 'aws', 'azure'
        ]
        
        # Gaming applications and patterns
        gaming_patterns = [
            'steam', 'game', 'minecraft', 'valorant', 'league', 'dota', 'csgo', 'cs2',
            'fortnite', 'apex', 'overwatch', 'rocket league', 'wow', 'gta', 'cyberpunk',
            'elden ring', 'fifa', 'nba', 'madden', 'call of duty', 'battlefield'
        ]
        
        # Communication applications
        comm_patterns = [
            'discord', 'telegram', 'whatsapp', 'messenger', 'skype', 'signal',
            'teams', 'slack', 'zoom', 'meet', 'facetime', 'viber'
        ]
        
        # Browsing applications
        browser_patterns = [
            'chrome', 'firefox', 'safari', 'edge', 'opera', 'brave', 'chromium'
        ]
        
        # Check work patterns
        for pattern in work_patterns:
            if pattern in app_lower or pattern in title_lower:
                return "Work"
        
        # Check gaming patterns
        for pattern in gaming_patterns:
            if pattern in app_lower or pattern in title_lower:
                return "Gaming"
        
        # Check communication patterns
        for pattern in comm_patterns:
            if pattern in app_lower or pattern in title_lower:
                return "Communication"
        
        # Check browser patterns
        for pattern in browser_patterns:
            if pattern in app_lower:
                return "Browsing"
        
        return "Other"
    
    def generate_wellness_insight(self, stats: dict):
        """
        Generate a wellness insight using AI if available, otherwise use rule-based approach
        """
        if self.use_ai and self.model:
            return self._ai_wellness_insight(stats)
        else:
            return self._rule_based_insight(stats)
    
    def _ai_wellness_insight(self, stats: dict):
        """Generate insight using AI model"""
        total_hours = stats["total_screen_time"] / 3600
        work_hours = stats["work_time"] / 3600
        gaming_hours = stats["gaming_time"] / 3600
        
        prompt = f"""Daily usage: {total_hours:.1f}h total, {work_hours:.1f}h work, {gaming_hours:.1f}h gaming.
Brief wellness tip (1 sentence):"""
        
        try:
            response = self.model(
                prompt, 
                max_tokens=50,
                temperature=0.3,
                stop=["\n"],
                echo=False
            )
            
            insight = response.get("choices", [{}])[0].get("text", "").strip()
            if insight and len(insight) > 10:  # Valid insight
                return insight
            else:
                return self._rule_based_insight(stats)
                
        except Exception as e:
            logger.debug(f"AI insight generation failed: {e}")
            return self._rule_based_insight(stats)
    
    def _rule_based_insight(self, stats: dict):
        """Generate insight using predefined rules"""
        total_hours = stats["total_screen_time"] / 3600
        work_hours = stats["work_time"] / 3600
        gaming_hours = stats["gaming_time"] / 3600
        
        if total_hours > 12:
            return "Very high screen time today - consider implementing the 20-20-20 rule for eye health."
        elif total_hours > 10:
            return "High screen time detected - remember to take regular breaks and stay hydrated."
        elif work_hours > 9:
            return "Long work session - productivity includes rest, so don't forget to recharge."
        elif gaming_hours > 4:
            return "Extended gaming session - great for fun, but remember to balance with physical activity."
        elif total_hours < 3:
            return "Light screen time today - excellent balance between digital and offline activities!"
        elif 4 <= total_hours <= 6:
            return "Balanced screen time today - you're maintaining healthy digital habits."
        else:
            return "Moderate screen usage today - keep up the good balance between work and leisure."