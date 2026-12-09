"""Storage interface and safe in-memory implementation for farm profiles."""
from __future__ import annotations
from copy import deepcopy
from threading import RLock
from .models import FarmProfile

class FarmProfileStore:
    def get(self, farm_id: str) -> FarmProfile:
        raise NotImplementedError
    def save(self, profile: FarmProfile) -> FarmProfile:
        raise NotImplementedError

class InMemoryFarmProfileStore(FarmProfileStore):
    """Development adapter only; replace with a persistent database adapter in production."""
    def __init__(self):
        self._profiles: dict[str, FarmProfile] = {}
        self._lock = RLock()

    def get(self, farm_id: str) -> FarmProfile:
        with self._lock:
            profile = self._profiles.get(farm_id)
            return deepcopy(profile) if profile else FarmProfile(farm_id=farm_id)

    def save(self, profile: FarmProfile) -> FarmProfile:
        with self._lock:
            self._profiles[profile.farm_id] = deepcopy(profile)
            return deepcopy(profile)
