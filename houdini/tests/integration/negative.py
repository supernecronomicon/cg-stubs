"""Deliberately invalid calls; each rejection is checked by run.py."""
import _pdgutils
import hou
import pdg


def polling_misuse(service: pdg.Service) -> None:
    required: _pdgutils.PDGNPollingClient = service.getPollingClient()
    optional = service.getPollingClient()
    optional.isConnected()
    if isinstance(optional, _pdgutils.PDGNPollingClient):
        wrong_result: str = optional.isConnected()
        optional.setPollingTime("ten")
        optional.start(123, "port")


def hou_misuse(verb: hou.SopVerb, geometry: hou.Geometry, dop: hou.DopObject) -> None:
    hou.Error(123)
    verb.execute(geometry, ["not geometry"])
    dop.guideGeometry("name", "not time")
