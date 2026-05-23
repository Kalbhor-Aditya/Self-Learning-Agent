from models.enums import PersonalityMode


PERSONALITY_CONFIGS = {
    PersonalityMode.FOCUSED.value: {
        "temperature_multiplier": 0.5,
        "max_steps": 5,
        "reflection_enabled": False,
        "prefer_existing_skills": True,
        "system_suffix": "Be direct and efficient. Use the simplest approach.",
    },
    PersonalityMode.CREATIVE.value: {
        "temperature_multiplier": 1.8,
        "max_steps": 15,
        "reflection_enabled": True,
        "prefer_existing_skills": False,
        "system_suffix": "Be creative. Consider novel approaches and combinations.",
    },
    PersonalityMode.ANALYTICAL.value: {
        "temperature_multiplier": 0.7,
        "max_steps": 20,
        "reflection_enabled": True,
        "prefer_existing_skills": True,
        "system_suffix": "Be thorough. Break down problems into small verifiable steps.",
    },
}


class PersonalityManager:
    def get_config(self, mode: str) -> dict:
        return PERSONALITY_CONFIGS.get(mode, PERSONALITY_CONFIGS[PersonalityMode.FOCUSED.value])

    def get_temperature(self, mode: str, base_temp: float) -> float:
        config = self.get_config(mode)
        return min(base_temp * config["temperature_multiplier"], 1.0)

    def get_max_steps(self, mode: str) -> int:
        return self.get_config(mode)["max_steps"]

    def reflection_enabled(self, mode: str) -> bool:
        return self.get_config(mode)["reflection_enabled"]
