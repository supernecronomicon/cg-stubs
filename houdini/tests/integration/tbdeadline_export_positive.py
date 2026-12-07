from typing import assert_type
from pdg.types.schedulers.tbdeadline import PDGNetMQRelay as ExportedRelay
from pdgutils import PDGNetMQRelay as CanonicalRelay
from pdg.job.callbackserver import CallbackServerAPI


def check(exported: ExportedRelay[CallbackServerAPI], canonical: CanonicalRelay[CallbackServerAPI]) -> None:
    assert_type(exported, CanonicalRelay[CallbackServerAPI])
    assert_type(canonical, ExportedRelay[CallbackServerAPI])
