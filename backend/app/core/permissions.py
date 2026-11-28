"""Permission levels and central authorization enforcement."""
from enum import Enum
from typing import Optional
from fastapi import HTTPException, status


class PermissionLevel(str, Enum):
    READ = "READ"
    PREPARE = "PREPARE"
    EXECUTE = "EXECUTE"


class CentralAuthorizer:
    @staticmethod
    def check_permission(
        required_level: PermissionLevel,
        current_level: PermissionLevel,
        action_name: str,
        approval_id: Optional[str] = None
    ) -> bool:
        levels = [PermissionLevel.READ, PermissionLevel.PREPARE, PermissionLevel.EXECUTE]
        if levels.index(current_level) < levels.index(required_level):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Permission denied: Action '{action_name}' requires level {required_level}, current level is {current_level}."
            )
        
        if required_level == PermissionLevel.EXECUTE and not approval_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Permission denied: Action '{action_name}' requires explicit human approval token."
            )
            
        return True
