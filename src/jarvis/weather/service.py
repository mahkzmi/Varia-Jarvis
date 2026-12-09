"""Bridge between Phase 04 farm-profile store and Phase 05 weather workflow."""
from datetime import date
from .workflow import assess_farm_day

def assess_registered_farm_day(agent, farm_id: str, day: date, **kwargs) -> dict:
    if not isinstance(farm_id, str) or not farm_id.strip():
        raise ValueError("farm_id must be a non-empty string")
    profile = agent.profile_store.get(farm_id)
    result = assess_farm_day(profile, day, **kwargs)
    result["farm_id"] = farm_id
    result["farm"] = {"location_name": profile.location_name, "crop": profile.crop,
                      "cultivar": profile.cultivar}
    return result
