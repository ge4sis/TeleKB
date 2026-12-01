import json
import math
import os
from typing import Optional, Union

class Settings:
    FILE_PATH = "settings.json"
    DEFAULT_MAX_IMAGE_SIZE_MB = 5
    
    def __init__(self):
        self.data = self._load()
        
    def _load(self):
        if not os.path.exists(self.FILE_PATH):
            return {}
        try:
            with open(self.FILE_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
                return data if isinstance(data, dict) else {}
        except (json.JSONDecodeError, OSError):
            return {}

    def reload(self):
        """Reload settings from disk without discarding in-memory data on read errors."""
        if not os.path.exists(self.FILE_PATH):
            return
        try:
            with open(self.FILE_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, dict):
                    self.data = data
        except (json.JSONDecodeError, OSError):
            pass

    def save(self):
        try:
            with open(self.FILE_PATH, "w", encoding="utf-8") as f:
                json.dump(self.data, f, indent=4)
        except OSError:
            pass
            
    def get(self, key, default=None):
        return self.data.get(key, default)
        
    def set(self, key, value):
        self.data[key] = value
        self.save()

    @staticmethod
    def parse_max_image_size_mb(val) -> Optional[float]:
        """Parse a non-negative finite MB limit, returning None when invalid."""
        if isinstance(val, bool) or val is None:
            return None
        try:
            parsed = float(val)
        except (TypeError, ValueError):
            return None
        if not math.isfinite(parsed) or parsed < 0:
            return None
        return parsed

    @staticmethod
    def normalize_number(val: float) -> Union[int, float]:
        """Return int for whole numbers so JSON and UI display stay clean."""
        return int(val) if float(val).is_integer() else float(val)

    def get_max_image_size_mb(self) -> float:
        """Return a non-negative image size limit in MB (0 = disabled), falling back to the default."""
        if "max_image_size_mb" not in self.data:
            return float(self.DEFAULT_MAX_IMAGE_SIZE_MB)
        parsed = self.parse_max_image_size_mb(self.data.get("max_image_size_mb"))
        return parsed if parsed is not None else float(self.DEFAULT_MAX_IMAGE_SIZE_MB)
