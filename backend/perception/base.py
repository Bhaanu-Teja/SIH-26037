from abc import ABC, abstractmethod

class PerceptionEngine(ABC):
    @abstractmethod
    def detect(self, objects, ego_state) -> list:
        pass
