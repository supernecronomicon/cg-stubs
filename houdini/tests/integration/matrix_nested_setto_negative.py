import hou


def reject(m2: hou.Matrix2, m3: hou.Matrix3, m4: hou.Matrix4) -> None:
    bad_rows: list[list[str]] = [["bad"]]
    m2.setTo(object())
    m3.setTo(object())
    m4.setTo(object())
    m2.setTo(bad_rows)
    m3.setTo(bad_rows)
    m4.setTo(bad_rows)
