"""
Configuration Manager for loading and managing application configuration.
Supports YAML and JSON formats with validation and hot-reloading.
"""
import json
import yaml
from pathlib import Path
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, ValidationError, Field
import logging

logger = logging.getLogger(__name__)


class ValidationResult(BaseModel):
    """Result of configuration validation."""
    is_valid: bool
    errors: List[str] = Field(default_factory=list)


class MonitoringConfig(BaseModel):
    """Monitoring-specific configuration."""
    default_interval: int = Field(ge=60, description="Default monitoring interval in seconds")
    max_retry_attempts: int = Field(ge=1, le=10)
    retry_backoff_factor: int = Field(ge=1)
    request_timeout: int = Field(ge=5, le=300)


class FeatureExtractionConfig(BaseModel):
    """Feature extraction configuration."""
    similarity_threshold: float = Field(ge=0.0, le=1.0)
    similarity_method: str = Field(pattern="^(cosine|jaccard|levenshtein)$")
    keywords: List[str] = Field(default_factory=list)


class MLConfig(BaseModel):
    """Machine learning configuration."""
    model_path: str
    confidence_high_threshold: float = Field(ge=0.0, le=1.0)
    confidence_medium_threshold: float = Field(ge=0.0, le=1.0)
    min_training_samples: int = Field(ge=10, default=100)


class NotificationConfig(BaseModel):
    """Notification configuration."""
    batch_window: int = Field(ge=0, description="Batching window in seconds")
    enable_email: bool = False
    enable_slack: bool = False
    enable_webhook: bool = False
    email_recipients: List[str] = Field(default_factory=list)
    slack_webhook_url: Optional[str] = None
    webhook_url: Optional[str] = None


class AppConfig(BaseModel):
    """Complete application configuration schema."""
    monitoring: MonitoringConfig
    feature_extraction: FeatureExtractionConfig
    ml: MLConfig
    notification: NotificationConfig
    
    class Config:
        extra = "forbid"  # Reject unknown fields


class ConfigurationManager:
    """
    Manages application configuration with validation and hot-reloading.
    
    Supports YAML and JSON configuration files with schema validation.
    Provides methods to get, update, and reload configuration at runtime.
    """
    
    def __init__(self, config_path: Optional[str] = None):
        """
        Initialize configuration manager.
        
        Args:
            config_path: Path to configuration file (YAML or JSON)
        """
        self._config_path = Path(config_path) if config_path else Path("config/app_config.yaml")
        self._config: Dict[str, Any] = {}
        self._observers: List[callable] = []
        
        # Load initial configuration
        if self._config_path.exists():
            self.reload_config()
        else:
            logger.warning(f"Configuration file not found: {self._config_path}")
            self._config = self._get_default_config()
    
    def _get_default_config(self) -> Dict[str, Any]:
        """Get default configuration."""
        return {
            "monitoring": {
                "default_interval": 3600,
                "max_retry_attempts": 3,
                "retry_backoff_factor": 2,
                "request_timeout": 30
            },
            "feature_extraction": {
                "similarity_threshold": 0.8,
                "similarity_method": "cosine",
                "keywords": []
            },
            "ml": {
                "model_path": "models/classifier.pkl",
                "confidence_high_threshold": 0.8,
                "confidence_medium_threshold": 0.5,
                "min_training_samples": 100
            },
            "notification": {
                "batch_window": 300,
                "enable_email": False,
                "enable_slack": False,
                "enable_webhook": False,
                "email_recipients": [],
                "slack_webhook_url": None,
                "webhook_url": None
            }
        }
    
    def get_config(self, key: str) -> Any:
        """
        Get configuration value by key.
        
        Args:
            key: Configuration key (supports dot notation, e.g., "monitoring.default_interval")
        
        Returns:
            Configuration value
        
        Raises:
            KeyError: If key not found
        """
        keys = key.split(".")
        value = self._config
        
        for k in keys:
            if isinstance(value, dict) and k in value:
                value = value[k]
            else:
                raise KeyError(f"Configuration key not found: {key}")
        
        return value
    
    def update_config(self, key: str, value: Any) -> ValidationResult:
        """
        Update configuration value.
        
        Args:
            key: Configuration key (supports dot notation)
            value: New value
        
        Returns:
            ValidationResult indicating success or failure
        """
        # Create a copy of current config
        new_config = self._deep_copy(self._config)
        
        # Update the value
        keys = key.split(".")
        target = new_config
        
        for k in keys[:-1]:
            if k not in target:
                target[k] = {}
            target = target[k]
        
        target[keys[-1]] = value
        
        # Validate the new configuration
        validation_result = self.validate_config(new_config)
        
        if validation_result.is_valid:
            self._config = new_config
            self._notify_observers()
            logger.info(f"Configuration updated: {key} = {value}")
        
        return validation_result
    
    def reload_config(self) -> bool:
        """
        Reload configuration from file.
        
        Returns:
            True if reload successful, False otherwise
        """
        try:
            # Load configuration file
            with open(self._config_path, 'r') as f:
                if self._config_path.suffix in ['.yaml', '.yml']:
                    new_config = yaml.safe_load(f)
                elif self._config_path.suffix == '.json':
                    new_config = json.load(f)
                else:
                    logger.error(f"Unsupported configuration file format: {self._config_path.suffix}")
                    return False
            
            # Validate configuration
            validation_result = self.validate_config(new_config)
            
            if not validation_result.is_valid:
                logger.error(f"Configuration validation failed: {validation_result.errors}")
                return False
            
            self._config = new_config
            self._notify_observers()
            logger.info(f"Configuration reloaded from {self._config_path}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to reload configuration: {e}")
            return False
    
    def validate_config(self, config: Dict[str, Any]) -> ValidationResult:
        """
        Validate configuration against schema.
        
        Args:
            config: Configuration dictionary to validate
        
        Returns:
            ValidationResult with validation status and errors
        """
        try:
            # Validate using Pydantic model
            AppConfig(**config)
            return ValidationResult(is_valid=True, errors=[])
            
        except ValidationError as e:
            errors = []
            for error in e.errors():
                field = ".".join(str(loc) for loc in error['loc'])
                message = error['msg']
                errors.append(f"{field}: {message}")
            
            return ValidationResult(is_valid=False, errors=errors)
        
        except Exception as e:
            return ValidationResult(is_valid=False, errors=[str(e)])
    
    def save_config(self, path: Optional[str] = None) -> bool:
        """
        Save current configuration to file.
        
        Args:
            path: Optional path to save to (defaults to current config path)
        
        Returns:
            True if save successful, False otherwise
        """
        save_path = Path(path) if path else self._config_path
        
        try:
            save_path.parent.mkdir(parents=True, exist_ok=True)
            
            with open(save_path, 'w') as f:
                if save_path.suffix in ['.yaml', '.yml']:
                    yaml.dump(self._config, f, default_flow_style=False)
                elif save_path.suffix == '.json':
                    json.dump(self._config, f, indent=2)
                else:
                    logger.error(f"Unsupported file format: {save_path.suffix}")
                    return False
            
            logger.info(f"Configuration saved to {save_path}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to save configuration: {e}")
            return False
    
    def register_observer(self, callback: callable) -> None:
        """
        Register an observer to be notified of configuration changes.
        
        Args:
            callback: Function to call when configuration changes
        """
        self._observers.append(callback)
    
    def _notify_observers(self) -> None:
        """Notify all observers of configuration change."""
        for observer in self._observers:
            try:
                observer(self._config)
            except Exception as e:
                logger.error(f"Error notifying observer: {e}")
    
    def _deep_copy(self, obj: Any) -> Any:
        """Create a deep copy of an object."""
        if isinstance(obj, dict):
            return {k: self._deep_copy(v) for k, v in obj.items()}
        elif isinstance(obj, list):
            return [self._deep_copy(item) for item in obj]
        else:
            return obj
    
    def get_all_config(self) -> Dict[str, Any]:
        """Get complete configuration dictionary."""
        return self._deep_copy(self._config)


# Global configuration manager instance
_config_manager: Optional[ConfigurationManager] = None


def get_config_manager(config_path: Optional[str] = None) -> ConfigurationManager:
    """
    Get global configuration manager instance.
    
    Args:
        config_path: Optional path to configuration file
    
    Returns:
        ConfigurationManager instance
    """
    global _config_manager
    
    if _config_manager is None:
        _config_manager = ConfigurationManager(config_path)
    
    return _config_manager
