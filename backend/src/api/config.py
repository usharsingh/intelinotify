"""Configuration management API endpoints."""
from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel
from typing import Dict, Any
import logging

from ..config.config_manager import get_config_manager

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/config", tags=["configuration"])


class ConfigUpdate(BaseModel):
    """Configuration update request."""
    config: Dict[str, Any]


class ConfigValidation(BaseModel):
    """Configuration validation request."""
    config: Dict[str, Any]


@router.get("")
def get_config():
    """Get current configuration."""
    try:
        config_manager = get_config_manager()
        config = config_manager.get_all_config()
        return {"config": config}
    except Exception as e:
        logger.error(f"Failed to get configuration: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve configuration"
        )


@router.put("")
def update_config(update: ConfigUpdate):
    """Update configuration."""
    try:
        config_manager = get_config_manager()
        
        # Validate first
        validation_result = config_manager.validate_config(update.config)
        if not validation_result.is_valid:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={"message": "Invalid configuration", "errors": validation_result.errors}
            )
        
        # Update configuration - update each key
        for key, value in update.config.items():
            config_manager.update_config(key, value)
        
        # Save to file
        config_manager.save_config()
        
        return {
            "message": "Configuration updated successfully",
            "config": config_manager.get_all_config()
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to update configuration: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update configuration"
        )


@router.post("/validate")
def validate_config(validation: ConfigValidation):
    """Validate configuration without applying."""
    try:
        config_manager = get_config_manager()
        validation_result = config_manager.validate_config(validation.config)
        
        return {
            "valid": validation_result.is_valid,
            "errors": validation_result.errors if not validation_result.is_valid else []
        }
    except Exception as e:
        logger.error(f"Failed to validate configuration: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to validate configuration"
        )

