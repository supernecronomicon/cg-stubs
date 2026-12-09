import hou

def exercise(name: str) -> None:
    wrong_missing: str = hou.getenv(name)
    wrong_none: None = hou.getenv(name, "fallback")
    hou.getenv(name, 7)
    wrong_config_missing: str = hou.getEnvConfigValue(name)
    wrong_config_none: None = hou.getEnvConfigValue(name, "fallback")
    hou.getEnvConfigValue(name, 7)
