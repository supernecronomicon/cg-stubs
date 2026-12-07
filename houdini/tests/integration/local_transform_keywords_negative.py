import hou
a = hou.Matrix4(1.)
b = hou.Matrix4(1.)
c = hou.Matrix4(1.)
# combineLocalTransform old_stub_keywords
hou.hmath.combineLocalTransform(local=a, world=b, parent_local=c)
# combineLocalTransform positional_omitted_parent_local
hou.hmath.combineLocalTransform(a, b)
# combineLocalTransform positional_none_parent_local
hou.hmath.combineLocalTransform(a, b, None)
# combineLocalTransform header_keywords_omitted_parent_local
hou.hmath.combineLocalTransform(local=a, parent_world=b)
# extractLocalTransform isolated_world_to_local
hou.hmath.extractLocalTransform(local=a, target_parent_world=b, target_parent_local=c)
# extractLocalTransform isolated_target_parent_world_to_parent_world
hou.hmath.extractLocalTransform(world=a, parent_world=b, target_parent_local=c)
# extractLocalTransform isolated_target_parent_local_to_parent_local
hou.hmath.extractLocalTransform(world=a, target_parent_world=b, parent_local=c)
