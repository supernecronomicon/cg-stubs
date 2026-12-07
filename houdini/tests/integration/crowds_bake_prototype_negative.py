"""Checker-only misuse shapes; never native calls."""
import hou


def exercise(stage: object, rule: hou.LopSelectionRule) -> None:
    hou.crowds.applyUsdProcedural(stage=stage, selection_rule=rule, camera_path="/Camera", resolution=(64, 48), lod_threshold=1.0, offscreen_quality=0.1, optimize_identical_poses=False, bake_prototype_agents="yes", bake_all_agents=False, frame=1.0, prototype_material="", instance_material="", default_material="")
    hou.crowds.applyUsdProcedural(stage=stage, selection_rule=rule, camera_path="/Camera", resolution=(64, 48), lod_threshold=1.0, offscreen_quality=0.1, optimize_identical_poses=False, bake_prototype_agents=False, bake_all_agents="yes", frame=1.0, prototype_material="", instance_material="", default_material="")
    hou.crowds.applyUsdProcedural(stage=stage, selection_rule=rule, camera_path="/Camera", resolution=(64, 48), lod_threshold=1.0, offscreen_quality=0.1, optimize_identical_poses=False, bake_all_agents=False, frame=1.0, prototype_material="", instance_material="", default_material="")
