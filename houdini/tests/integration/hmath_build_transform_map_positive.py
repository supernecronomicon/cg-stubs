from collections.abc import Sequence
from typing import assert_type
import hou

class TransformComponents(dict[str, tuple[float, float, float]]):
    pass

def check() -> None:
    entries: dict[str, tuple[float, float, float]] = {
        'translate': (2.0, 3.0, 4.0), 'rotate': (0.0, 0.0, 0.0),
        'scale': (1.0, 1.0, 1.0), 'shear': (0.0, 0.0, 0.0),
        'pivot': (0.0, 0.0, 0.0), 'pivot_rotate': (0.0, 0.0, 0.0),
    }
    scale: dict[str, tuple[float, float, float]] = {
        **entries, 'translate': (0.0, 0.0, 0.0), 'scale': (2.0, 3.0, 4.0),
    }
    assert_type(hou.hmath.buildTransform(entries, transform_order='srt', rotate_order='xyz'), hou.Matrix4)
    assert_type(hou.hmath.buildTransform(TransformComponents(entries), transform_order='srt', rotate_order='xyz'), hou.Matrix4)
    assert_type(hou.hmath.buildTransform(scale, transform_order='trs', rotate_order='zyx'), hou.Matrix4)

class FloatValues:
    def __len__(self) -> int:
        return 3
    def __getitem__(self, index: int, /) -> float:
        return 2.0

# Static preservation of the existing generated value domain; not native input proof.
def check_preserved_values(v2: dict[str, hou.Vector2], v3: dict[str, hou.Vector3],
                           v4: dict[str, hou.Vector4], q: dict[str, hou.Quaternion],
                           seq: dict[str, Sequence[float]], structural: dict[str, FloatValues]) -> None:
    assert_type(hou.hmath.buildTransform(v2), hou.Matrix4)
    assert_type(hou.hmath.buildTransform(v3), hou.Matrix4)
    assert_type(hou.hmath.buildTransform(v4), hou.Matrix4)
    assert_type(hou.hmath.buildTransform(q), hou.Matrix4)
    assert_type(hou.hmath.buildTransform(seq), hou.Matrix4)
    assert_type(hou.hmath.buildTransform(structural), hou.Matrix4)
