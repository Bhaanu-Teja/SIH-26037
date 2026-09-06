from abc import ABC, abstractmethod
from pathlib import Path

class DatasetAdapter(ABC):
    @abstractmethod
    def get_frame(self, frame_idx: int): pass
    @abstractmethod
    def get_annotations(self, frame_idx: int) -> list: pass

class IDDAdapter(DatasetAdapter):
    def __init__(self, idd_path: str = None):
        self.path = Path(idd_path) if idd_path else None
        self.available = self.path is not None and self.path.exists()
    def get_frame(self, frame_idx): pass
    def get_annotations(self, frame_idx) -> list: return []

class SyntheticDataAdapter(DatasetAdapter):
    def get_frame(self, frame_idx): return None
    def get_annotations(self, frame_idx) -> list: return []
