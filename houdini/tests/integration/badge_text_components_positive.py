"""Checker-only badge and text components; never execute against the SDK."""
from typing import assert_type
import hou

def check(editor: hou.NetworkEditor, drawable: hou.TextDrawable) -> None:
    assert_type(editor.badges(), tuple[tuple[str, str, str, str], ...])
    assert_type(editor.textBadges(), tuple[tuple[str, str, str, str], ...])
    assert_type(drawable.size("label"), tuple[float, float])
    assert_type(hou.ui.selectParmTag(), tuple[str, str])
    broad_badges: tuple[tuple[str, ...], ...] = editor.badges()
    broad_text_badges: tuple[tuple[str, ...], ...] = editor.textBadges()
    broad_size: tuple[float, ...] = drawable.size("label")
    broad_tag: tuple[str, ...] = hou.ui.selectParmTag()
