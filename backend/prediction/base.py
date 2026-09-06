from abc import ABC, abstractmethod

class PredictionEngine(ABC):
    @abstractmethod
    def predict(self, tracks: list) -> dict:
        pass
    @abstractmethod
    def get_uncertainties(self, tracks: list) -> dict:
        pass
