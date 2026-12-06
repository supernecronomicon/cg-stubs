from pdg.hda.ropwrapper import RopWrapper

RopWrapper(None)
RopWrapper.wrapRopsFile(3, "output", None, "1.0")
RopWrapper.wrapRopsJson({"nodes": "bad"}, "output", None, "1.0")
RopWrapper.wrapRopsJson({"nodes": []}, "output", None)
