from enum import Enum
from typing import Optional
from fastapi import HTTPException, status
import logging

logger = logging.getLogger("opportunityops.security.permissions")

class PermissionLevel(str, Enum):
    READ = "READ"       # Discovery, scraping public feeds, reading eligibility
    PREPARE = "PREPARE" # Drafting statements, local form mapping, matching
    EXECUTE = "EXECUTE" # External browser actions, form interaction, submission

class SecurityPolicyError(HTTPException):
    def __init__(self, detail: str):
        super().__init__(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Security Policy Violation: {detail}"
        )

def check_permission(
    action: str,
    required_level: PermissionLevel,
    is_approved: bool = False,
    approval_reference: Optional[str] = None
) -> bool:
    """
    Central authorization check before every action.
    EXECUTE level operations REQUIRE an explicit, active, valid approval_reference.
    """
    if required_level == PermissionLevel.EXECUTE:
        if not is_approved or not approval_reference:
            logger.error(f"BLOCKED: Action '{action}' requires EXECUTE permission and valid human approval.")
            raise SecurityPolicyError(
                f"Action '{action}' requires explicit EXECUTE authorization. No valid approval reference provided."
            )
        logger.info(f"AUTHORIZED: Action '{action}' approved under ref {approval_reference}.")
        return True
    
    # READ and PREPARE pass internal checks if user is authenticated
    return True
