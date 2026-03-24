"""
Quick test script to verify the setup is working correctly.
Run this to check if all imports and basic functionality work.
"""
import sys
from pathlib import Path

def test_imports():
    """Test that all required packages can be imported."""
    print("Testing imports...")
    
    try:
        import fastapi
        print("✓ FastAPI imported successfully")
    except ImportError as e:
        print(f"✗ FastAPI import failed: {e}")
        return False
    
    try:
        import pydantic
        print("✓ Pydantic imported successfully")
    except ImportError as e:
        print(f"✗ Pydantic import failed: {e}")
        return False
    
    try:
        import yaml
        print("✓ PyYAML imported successfully")
    except ImportError as e:
        print(f"✗ PyYAML import failed: {e}")
        return False
    
    try:
        import sqlalchemy
        print("✓ SQLAlchemy imported successfully")
    except ImportError as e:
        print(f"✗ SQLAlchemy import failed: {e}")
        return False
    
    return True


def test_config_manager():
    """Test the configuration manager."""
    print("\nTesting Configuration Manager...")
    
    try:
        from src.config.config_manager import ConfigurationManager, ValidationResult
        print("✓ ConfigurationManager imported successfully")
        
        # Create a test config manager
        config_path = Path("config/app_config.yaml")
        if not config_path.exists():
            print(f"✗ Config file not found: {config_path}")
            return False
        
        manager = ConfigurationManager(config_path)
        print("✓ ConfigurationManager initialized successfully")
        
        # Test getting config
        interval = manager.get_config("default_monitoring_interval")
        print(f"✓ Got config value: default_monitoring_interval = {interval}")
        
        # Test validation
        result = manager.validate_config()
        if result.is_valid:
            print("✓ Configuration validation passed")
        else:
            print(f"✗ Configuration validation failed: {result.errors}")
            return False
        
        return True
        
    except Exception as e:
        print(f"✗ Configuration Manager test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_settings():
    """Test the settings module."""
    print("\nTesting Settings...")
    
    try:
        # Check if .env file exists
        env_file = Path(".env")
        if not env_file.exists():
            print("⚠ .env file not found. Copy .env.example to .env and configure it.")
            print("  For now, we'll skip settings test.")
            return True
        
        from src.config.settings import get_settings
        print("✓ Settings module imported successfully")
        
        settings = get_settings()
        print(f"✓ Settings loaded successfully")
        print(f"  - Database URL: {settings.DATABASE_URL[:20]}...")
        print(f"  - API Port: {settings.API_PORT}")
        print(f"  - Log Level: {settings.LOG_LEVEL}")
        
        return True
        
    except Exception as e:
        print(f"✗ Settings test failed: {e}")
        print("  Make sure to create .env file from .env.example")
        return False


def test_file_structure():
    """Test that all required files and directories exist."""
    print("\nTesting File Structure...")
    
    required_files = [
        "src/__init__.py",
        "src/config/__init__.py",
        "src/config/settings.py",
        "src/config/config_manager.py",
        "config/app_config.yaml",
        "config/schema.sql",
        "requirements.txt",
        "pytest.ini",
        ".env.example",
    ]
    
    all_exist = True
    for file_path in required_files:
        path = Path(file_path)
        if path.exists():
            print(f"✓ {file_path}")
        else:
            print(f"✗ {file_path} - NOT FOUND")
            all_exist = False
    
    return all_exist


def main():
    """Run all tests."""
    print("=" * 60)
    print("IntelliNotify Setup Verification")
    print("=" * 60)
    
    results = []
    
    # Test file structure
    results.append(("File Structure", test_file_structure()))
    
    # Test imports (only if packages are installed)
    print("\n" + "=" * 60)
    print("NOTE: Import tests will fail if you haven't run 'pip install -r requirements.txt'")
    print("=" * 60)
    results.append(("Package Imports", test_imports()))
    
    # Test configuration manager
    results.append(("Configuration Manager", test_config_manager()))
    
    # Test settings
    results.append(("Settings Module", test_settings()))
    
    # Print summary
    print("\n" + "=" * 60)
    print("SUMMARY")
    print("=" * 60)
    
    for name, passed in results:
        status = "✓ PASSED" if passed else "✗ FAILED"
        print(f"{name}: {status}")
    
    all_passed = all(result[1] for result in results)
    
    print("\n" + "=" * 60)
    if all_passed:
        print("✓ ALL TESTS PASSED!")
        print("\nNext steps:")
        print("1. Copy .env.example to .env and configure it")
        print("2. Set up PostgreSQL database")
        print("3. Run: pip install -r requirements.txt")
        print("4. Run: python -c \"import nltk; nltk.download('punkt'); nltk.download('stopwords')\"")
    else:
        print("✗ SOME TESTS FAILED")
        print("\nPlease fix the issues above before proceeding.")
    print("=" * 60)
    
    return 0 if all_passed else 1


if __name__ == "__main__":
    sys.exit(main())
