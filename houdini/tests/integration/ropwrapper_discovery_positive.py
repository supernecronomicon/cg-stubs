from typing import assert_type
from pdg.hda.ropconfig import RopConfig
from pdg.hda.ropwrapper import RopWrapper

config = RopConfig("owned-output", None, "1.0", {
    "assetname": "bounded_asset", "assetlabel": "Bounded Asset", "assetfile": "bounded.hda",
    "roptype": "geometry", "ropname": "bounded_rop"})
assert_type(RopWrapper(config), RopWrapper)
assert_type(RopWrapper.wrapRopsFile("input.json", "owned-output", None, "1.0"), None)
assert_type(RopWrapper.wrapRopsJson({"nodes": []}, "owned-output", None, "1.0"), None)
