from typing import assert_type
import pdg


def check_environment_metadata(item: pdg.WorkItem) -> None:
    assert_type(item.clearEnvironment(), None)
    assert_type(item.addEnvironmentVar('TYPING_ENV_INTEGER', 7), None)
    item.addEnvironmentVar('TYPING_ENV_FLOAT', 1.25)
    item.addEnvironmentVar('TYPING_ENV_STRING', 'checked')
    assert_type(item.envLookup('TYPING_ENV_INTEGER'), int | float | str | None)
    assert_type(item.hasEnvironmentVar('TYPING_ENV_INTEGER'), bool)
