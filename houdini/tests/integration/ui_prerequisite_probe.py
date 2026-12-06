"""Run only after a reviewed isolated Houdini UI launch with waitforui.

This checks prerequisites. It does not establish complete API usage or inventory.
"""
import json
import os
from pathlib import Path

import hou


def main():
    root = Path(os.environ['HOUDINI_UI_PROBE_ROOT'])
    receipt = json.loads((root / 'receipt.json').read_text())
    assert receipt['nonce'] == os.environ['HOUDINI_UI_PROBE_NONCE']
    assert os.environ['HOUDINI_USER_PREF_DIR'] == str(root / 'prefs22.0')
    result = {'startup_script_reached': True, 'ui_available': False,
              'main_window_available': False, 'network_editor_available': False,
              'checkbox_created': False, 'hip_path_and_dirty_flag_unchanged': False, 'application_readiness': False,
              'complete': False, 'api_usage_credit': 0, 'newly_typed': 0}
    try:
        result['ui_available'] = hou.isUIAvailable()
        if not result['ui_available']:
            return
        from PySide6 import QtCore, QtWidgets
        before = (hou.hipFile.path(), hou.hipFile.hasUnsavedChanges())
        result['qapplication_available'] = QtWidgets.QApplication.instance() is not None
        result['main_window_available'] = isinstance(hou.qt.mainWindow(), QtWidgets.QWidget)
        pane = hou.ui.paneTabOfType(hou.paneTabType.NetworkEditor)
        result['network_editor_available'] = isinstance(pane, hou.NetworkEditor)
        widget = QtWidgets.QCheckBox()
        try:
            result['checkbox_created'] = isinstance(widget, QtWidgets.QCheckBox)
        finally:
            widget.close()
            widget.deleteLater()
            QtWidgets.QApplication.sendPostedEvents(None, QtCore.QEvent.Type.DeferredDelete)
        result['hip_path_and_dirty_flag_unchanged'] = before == (hou.hipFile.path(), hou.hipFile.hasUnsavedChanges())
        result['application_readiness'] = (result['qapplication_available'] and result['main_window_available']
                                           and result['checkbox_created'] and result['hip_path_and_dirty_flag_unchanged'])
        result['complete'] = True
    except Exception as error:
        # Keep arbitrary exception values, paths and possible environment data out.
        result['error_type'] = type(error).__name__
    finally:
        (root / 'ui-prerequisite.json').write_text(json.dumps(result, indent=2) + '\n')
        hou.exit(0 if result['complete'] else 1, suppress_save_prompt=True)


main()
