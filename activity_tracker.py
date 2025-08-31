import psutil
import time
import logging
from datetime import datetime
from typing import Optional, Dict, Any
import platform

# Platform-specific imports
if platform.system() == "Windows":
    try:
        import win32gui
        import win32process
    except ImportError:
        win32gui = None
        win32process = None
elif platform.system() == "Darwin":
    try:
        from AppKit import NSWorkspace
    except ImportError:
        NSWorkspace = None
elif platform.system() == "Linux":
    try:
        import subprocess
    except ImportError:
        subprocess = None

logger = logging.getLogger(__name__)

class ActivityTracker:
    """Cross-platform activity tracking service"""
    
    def __init__(self):
        self.current_app = None
        self.current_title = None
        self.session_start = None
        self.platform = platform.system()
        
    def get_active_window_info(self) -> Optional[Dict[str, Any]]:
        """Get information about the currently active window"""
        try:
            if self.platform == "Windows" and win32gui:
                return self._get_windows_active_window()
            elif self.platform == "Darwin" and NSWorkspace:
                return self._get_macos_active_window()
            elif self.platform == "Linux":
                return self._get_linux_active_window()
            else:
                return self._get_fallback_active_process()
        except Exception as e:
            logger.error(f"Error getting active window info: {e}")
            return None
    
    def _get_windows_active_window(self) -> Optional[Dict[str, Any]]:
        """Get active window info on Windows"""
        try:
            hwnd = win32gui.GetForegroundWindow()
            window_title = win32gui.GetWindowText(hwnd)
            _, pid = win32process.GetWindowThreadProcessId(hwnd)
            process = psutil.Process(pid)
            return {
                "application": process.name(),
                "title": window_title,
                "pid": str(pid)
            }
        except Exception:
            return None
    
    def _get_macos_active_window(self) -> Optional[Dict[str, Any]]:
        """Get active window info on macOS"""
        try:
            active_app = NSWorkspace.sharedWorkspace().activeApplication()
            return {
                "application": active_app.get('NSApplicationName', 'Unknown'),
                "title": active_app.get('NSApplicationName', 'Unknown'),
                "pid": str(active_app.get('NSApplicationProcessIdentifier', 0))
            }
        except Exception:
            return None
    
    def _get_linux_active_window(self) -> Optional[Dict[str, Any]]:
        """Get active window info on Linux using xdotool"""
        try:
            # Try to get active window using xdotool
            result = subprocess.run(['xdotool', 'getactivewindow'], 
                                  capture_output=True, text=True, timeout=5)
            if result.returncode == 0:
                window_id = result.stdout.strip()
                
                # Get window title
                title_result = subprocess.run(['xdotool', 'getwindowname', window_id],
                                            capture_output=True, text=True, timeout=5)
                window_title = title_result.stdout.strip() if title_result.returncode == 0 else "Unknown"
                
                # Get process info
                pid_result = subprocess.run(['xdotool', 'getwindowpid', window_id],
                                          capture_output=True, text=True, timeout=5)
                if pid_result.returncode == 0:
                    pid = int(pid_result.stdout.strip())
                    process = psutil.Process(pid)
                    return {
                        "application": process.name(),
                        "title": window_title,
                        "pid": str(pid)
                    }
        except Exception as e:
            logger.debug(f"Linux window tracking failed: {e}")
        
        return None
    
    def _get_fallback_active_process(self) -> Optional[Dict[str, Any]]:
        """Fallback method using process CPU usage as indicator"""
        try:
            # Find the process with highest CPU usage as a proxy for active app
            processes = []
            for proc in psutil.process_iter(['pid', 'name', 'cpu_percent']):
                try:
                    proc_info = proc.info
                    if proc_info['cpu_percent'] > 0:
                        processes.append(proc_info)
                except psutil.NoSuchProcess:
                    pass
            
            if processes:
                # Sort by CPU usage and get the top process
                active_proc = max(processes, key=lambda x: x['cpu_percent'])
                return {
                    "application": active_proc['name'],
                    "title": active_proc['name'],
                    "pid": str(active_proc['pid'])
                }
        except Exception as e:
            logger.error(f"Fallback process detection failed: {e}")
        
        return None
    
    def get_system_stats(self) -> Dict[str, Any]:
        """Get current system statistics"""
        try:
            return {
                "cpu_percent": psutil.cpu_percent(interval=1),
                "memory_percent": psutil.virtual_memory().percent,
                "timestamp": datetime.now().isoformat()
            }
        except Exception as e:
            logger.error(f"Error getting system stats: {e}")
            return {}
    
    def is_idle(self, threshold_seconds: int = 300) -> bool:
        """Check if the system has been idle for more than threshold seconds"""
        try:
            # Simple heuristic: low CPU usage might indicate idle state
            cpu_usage = psutil.cpu_percent(interval=1)
            return cpu_usage < 5.0  # Less than 5% CPU usage
        except Exception:
            return False
