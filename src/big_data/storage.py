"""
Data storage management.
"""

from typing import Any, Dict, List, Optional
import logging
import json

logger = logging.getLogger(__name__)


class DataStorage:
    """Manages data storage operations."""
    
    def __init__(self, storage_type: str = "database"):
        """
        Initialize data storage.
        
        Args:
            storage_type: Type of storage ('database', 'file', 'memory')
        """
        self.storage_type = storage_type
        self._memory_store: Dict[str, Any] = {}
    
    def save(self, key: str, data: Any) -> bool:
        """
        Save data to storage.
        
        Args:
            key: Storage key/identifier
            data: Data to save
            
        Returns:
            True if successful
        """
        try:
            if self.storage_type == "memory":
                self._memory_store[key] = data
            elif self.storage_type == "file":
                self._save_to_file(key, data)
            elif self.storage_type == "database":
                self._save_to_database(key, data)
            
            logger.info(f"Saved data with key: {key}")
            return True
        except Exception as e:
            logger.error(f"Error saving data: {e}")
            return False
    
    def load(self, key: str) -> Optional[Any]:
        """
        Load data from storage.
        
        Args:
            key: Storage key/identifier
            
        Returns:
            Loaded data or None
        """
        try:
            if self.storage_type == "memory":
                return self._memory_store.get(key)
            elif self.storage_type == "file":
                return self._load_from_file(key)
            elif self.storage_type == "database":
                return self._load_from_database(key)
        except Exception as e:
            logger.error(f"Error loading data: {e}")
            return None
    
    def delete(self, key: str) -> bool:
        """
        Delete data from storage.
        
        Args:
            key: Storage key/identifier
            
        Returns:
            True if successful
        """
        try:
            if self.storage_type == "memory":
                if key in self._memory_store:
                    del self._memory_store[key]
            
            logger.info(f"Deleted data with key: {key}")
            return True
        except Exception as e:
            logger.error(f"Error deleting data: {e}")
            return False
    
    def list_keys(self) -> List[str]:
        """
        List all storage keys.
        
        Returns:
            List of keys
        """
        if self.storage_type == "memory":
            return list(self._memory_store.keys())
        return []
    
    def _save_to_file(self, key: str, data: Any) -> None:
        """Save data to file."""
        filename = f"{key}.json"
        with open(filename, 'w') as f:
            json.dump(data, f)
    
    def _load_from_file(self, key: str) -> Any:
        """Load data from file."""
        filename = f"{key}.json"
        with open(filename, 'r') as f:
            return json.load(f)
    
    def _save_to_database(self, key: str, data: Any) -> None:
        """Save data to database."""
        # Placeholder for database save
        pass
    
    def _load_from_database(self, key: str) -> Any:
        """Load data from database."""
        # Placeholder for database load
        pass


# Module-level convenience functions
_default_storage = DataStorage("memory")


def save_data(key: str, data: Any) -> bool:
    """
    Save data using default storage.
    
    Args:
        key: Storage key
        data: Data to save
        
    Returns:
        True if successful
    """
    return _default_storage.save(key, data)


def load_data(key: str) -> Optional[Any]:
    """
    Load data using default storage.
    
    Args:
        key: Storage key
        
    Returns:
        Loaded data or None
    """
    return _default_storage.load(key)
