import os
from pathlib import Path
from backend.app.config import settings
import logging

logger = logging.getLogger("opportunityops.security.kill_switch")

class KillSwitchEngagedException(Exception):
    def __init__(self, message: str = "Emergency Kill Switch is actively engaged. All agent execution halted."):
        super().__init__(message)

def is_kill_switch_active() -> bool:
    """Checks whether the emergency persistent kill switch file exists."""
    return os.path.exists(settings.KILL_SWITCH_FILE)

def engage_kill_switch(reason: str = "Manual emergency operator override") -> bool:
    """Activates the persistent kill switch, immediately blocking all further agent actions."""
    try:
        path = Path(settings.KILL_SWITCH_FILE)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f"ENGAGED\nReason: {reason}\nTimestamp: {os.path.getmtime(settings.KILL_SWITCH_FILE) if path.exists() else ''}")
        logger.critical(f"EMERGENCY KILL SWITCH ENGAGED: {reason}")
        return True
    except Exception as e:
        logger.error(f"Failed to engage kill switch file: {e}")
        return False

def disengage_kill_switch() -> bool:
    """Disengages the kill switch to resume normal operations."""
    try:
        if os.path.exists(settings.KILL_SWITCH_FILE):
            os.remove(settings.KILL_SWITCH_FILE)
            logger.info("Emergency kill switch disengaged. System restored to normal state.")
            return True
        return False
    except Exception as e:
        logger.error(f"Failed to disengage kill switch file: {e}")
        return False

def assert_kill_switch_safe():
    """Raises KillSwitchEngagedException if the kill switch is currently engaged."""
    if is_kill_switch_active():
        raise KillSwitchEngagedException()
