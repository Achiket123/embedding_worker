
from abc import ABC, abstractmethod



class JobRepo(ABC):
    @abstractmethod
    def consume(self, channel_name: str):...
