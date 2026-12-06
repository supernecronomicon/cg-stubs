from typing import assert_type
import pdg.scheduler
import hou
from houtypes import ParmCallbackKwargs

def checked(kwargs: ParmCallbackKwargs, top: hou.TopNode) -> None:
    result = pdg.scheduler.submitGraphAsJob(kwargs, top, "checked", quiet=True)
    if isinstance(result, tuple):
        uri, identity = result
        assert_type(uri, str | None)
        assert_type(identity, object)
        if isinstance(identity, dict):
            assert identity.get("answer") == 23
        elif isinstance(identity, str):
            identity.upper()
