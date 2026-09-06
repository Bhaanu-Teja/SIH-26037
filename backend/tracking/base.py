from abc import ABC, abstractmethod

class Tracker(ABC):
    @abstractmethod
    def update(self, detections: list) -> list:
        pass
    @abstractmethod
    def reset(self):
        pass
