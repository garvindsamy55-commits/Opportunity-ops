import pytest
from fastapi import HTTPException
from app.core.permissions import CentralAuthorizer, PermissionLevel

def test_read_and_prepare_permissions_pass():
    assert CentralAuthorizer.check_permission(
        required_level=PermissionLevel.READ,
        current_level=PermissionLevel.READ,
        action_name="Fetch Opportunities"
    ) is True

    assert CentralAuthorizer.check_permission(
        required_level=PermissionLevel.PREPARE,
        current_level=PermissionLevel.PREPARE,
        action_name="Draft Application"
    ) is True

def test_execute_without_approval_fails():
    with pytest.raises(HTTPException) as exc_info:
        CentralAuthorizer.check_permission(
            required_level=PermissionLevel.EXECUTE,
            current_level=PermissionLevel.EXECUTE,
            action_name="Submit Form",
            approval_id=None
        )
    assert exc_info.value.status_code == 403
    assert "explicit human approval" in exc_info.value.detail

def test_execute_with_approval_passes():
    assert CentralAuthorizer.check_permission(
        required_level=PermissionLevel.EXECUTE,
        current_level=PermissionLevel.EXECUTE,
        action_name="Submit Form",
        approval_id="appr_single_use_token_999"
    ) is True
