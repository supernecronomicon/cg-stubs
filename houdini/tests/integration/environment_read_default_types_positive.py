from typing import assert_type
import hou

def exercise(name: str) -> None:
    assert_type(hou.getenv(name, "fallback"), str)
    assert_type(hou.getenv(name, ""), str)
    assert_type(hou.getenv(name), str | None)
    assert_type(hou.getenv(name, None), str | None)
    assert_type(hou.getEnvConfigValue(name, default_value="fallback"), str)
    assert_type(hou.getEnvConfigValue(name, default_value=""), str)
    assert_type(hou.getEnvConfigValue(name), str | None)
    assert_type(hou.getEnvConfigValue(name, default_value=None), str | None)
