"""Static callers only; stage typing is inherited and not assessed here."""
from typing import assert_type
import hou


def exercise(stage: object, rule: hou.LopSelectionRule) -> None:
    assert_type(hou.crowds.applyUsdProcedural(stage, rule, "/Camera", (64, 48), 1.0, 0.1, False, False, False, 1.0, "", "", ""), None)
    assert_type(hou.crowds.applyUsdProcedural(stage, rule, "/Camera", (64, 48), 1.0, 0.1, False, True, False, 1.0, "", "", ""), None)
    assert_type(hou.crowds.applyUsdProcedural(stage=stage, selection_rule=rule, camera_path="/Camera", resolution=(64, 48), lod_threshold=1.0, offscreen_quality=0.1, optimize_identical_poses=False, bake_prototype_agents=False, bake_all_agents=False, frame=1.0, prototype_material="", instance_material="", default_material=""), None)
    assert_type(hou.crowds.applyUsdProcedural(stage=stage, selection_rule=rule, camera_path="/Camera", resolution=(64, 48), lod_threshold=1.0, offscreen_quality=0.1, optimize_identical_poses=False, bake_prototype_agents=True, bake_all_agents=False, frame=1.0, prototype_material="", instance_material="", default_material=""), None)
