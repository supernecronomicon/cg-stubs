"""Expected-valid calls; never execute this file in a Python runtime."""
from types import ModuleType
from typing import assert_type

import _pdgutils
import hou
import hwebserver
import pdg
import pdg.hda.ropconfig
import pdg.parms
import pdg.hda.ropwrapper
import pdg.job.mqrelay


def polling_queries(service: pdg.Service) -> None:
    client = service.getPollingClient()
    assert_type(client, _pdgutils.PDGNPollingClient | None)
    if client is not None:
        assert_type(client, _pdgutils.PDGNPollingClient)
        assert_type(client.isConnected(), bool)
        assert_type(client.getNumReceivedMessages(), int)
        assert_type(client.clientName(), str)
        assert_type(client.setPollingTime(10), None)
    if isinstance(client, _pdgutils.PDGNPollingClient):
        assert_type(client, _pdgutils.PDGNPollingClient)
        assert_type(client.netTimeout(), int)


def nullable_calls(verb: hou.SopVerb, geometry: hou.Geometry, dop: hou.DopObject) -> None:
    assert_type(hou.Error(None), hou.Error)
    assert_type(verb.execute(geometry, [None]), None)
    assert_type(dop.guideGeometry(None, 0.0), tuple[hou.Geometry | None, hou.Matrix4])


def web_reexports() -> None:
    assert_type(hou.webServer.haio, ModuleType)
    assert_type(hwebserver.haio, ModuleType)
