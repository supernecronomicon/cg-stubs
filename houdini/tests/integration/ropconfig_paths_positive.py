from typing import assert_type
from pdg.hda.ropconfig import RopConfig
import pdg.parms as parms

config = RopConfig("/not-created-output", None, "1.0", {
    "assetname": "bounded_asset", "assetlabel": "Bounded Asset", "assetfile": "bounded.hda",
    "roptype": "geometry", "ropname": "bounded_rop"})
assert_type(config, RopConfig)
assert_type(config.asset_name, str)
assert_type(config.asset_file, str)
assert_type(config.asset_version, str)
assert_type(config.fetch_batch, bool)
assert_type(config.dive_toggle, tuple[str, str, bool] | None)
assert_type(config.folders, list[tuple[str, str]])
assert_type(config.rop_parms, dict[str, list[str]])
assert_type(parms.getBaseOutputDir(), str)
assert_type(parms.pathHasExtension("render.exr"), bool)
assert_type(parms.appendPathExtension("render", "exr"), str)
