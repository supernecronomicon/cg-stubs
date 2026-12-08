"""Annotation exclusions only; no native rejection claim."""
import hou

def check(editor: hou.NetworkEditor, drawable: hou.TextDrawable) -> None:
    wrong_badges_width: tuple[tuple[str, str, str], ...] = editor.badges()
    wrong_badges_element: tuple[tuple[int, int, int, int], ...] = editor.badges()
    wrong_text_badges_width: tuple[tuple[str, str, str], ...] = editor.textBadges()
    wrong_text_badges_element: tuple[tuple[int, int, int, int], ...] = editor.textBadges()
    wrong_size_width: tuple[float, float, float] = drawable.size("label")
    wrong_size_element: tuple[str, str] = drawable.size("label")
    wrong_tag_width: tuple[str, str, str] = hou.ui.selectParmTag()
    wrong_tag_element: tuple[int, int] = hou.ui.selectParmTag()
