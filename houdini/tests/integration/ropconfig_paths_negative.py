from pdg.hda.ropconfig import RopConfig
import pdg.parms as parms

RopConfig(12, None, "1.0", {
    "assetname": "bounded_asset", "assetlabel": "Bounded Asset", "assetfile": "bounded.hda",
    "roptype": "geometry", "ropname": "bounded_rop"})
RopConfig("output", 12, "1.0", {
    "assetname": "bounded_asset", "assetlabel": "Bounded Asset", "assetfile": "bounded.hda",
    "roptype": "geometry", "ropname": "bounded_rop"})
RopConfig("output", None, 12, {
    "assetname": "bounded_asset", "assetlabel": "Bounded Asset", "assetfile": "bounded.hda",
    "roptype": "geometry", "ropname": "bounded_rop"})
RopConfig("output", None, "1.0", {
    "assetname": 12, "assetlabel": "Bounded Asset", "assetfile": "bounded.hda",
    "roptype": "geometry", "ropname": "bounded_rop"})
parms.getBaseOutputDir("extra")
parms.pathHasExtension(12)
parms.appendPathExtension("render", 12)
