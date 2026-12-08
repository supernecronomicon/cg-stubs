from collections import UserList
from collections.abc import Sequence
from typing import assert_type
import pdg


def check_output_metadata(item: pdg.WorkItem, paths: Sequence[str]) -> None:
    assert_type(item.addExpectedOutputFile('expected_a', tag='typing_main', own=False), None)
    assert_type(item.addExpectedOutputFiles(('expected_b', 'expected_c'), tag='typing_main', own=False), None)
    assert_type(item.addOutputFile('actual_a', tag='typing_main', hash=17, own=False), None)
    assert_type(item.addOutputFiles(['actual_b', 'actual_c'], tag='typing_main', hashes=[23, 29], own=False), None)
    item.addOutputFiles(('actual_d', 'actual_e'), tag=['typing_alpha', 'typing_beta'], hashes=(31, 37), own=False)
    assert_type(item.outputFilesForTag('typing_main', include_expected=True), list[pdg.File])
    assert_type(item.firstOutputFileForTag('typing_main'), str)
    assert_type(item.clearExpectedOutputFiles(), None)
    assert_type(item.clearOutputFiles(), None)
    assert_type(item.addExpectedOutputFiles(paths, tag='typing_support', own=False), None)
    assert_type(item.addOutputFiles(paths, tag='typing_support', own=False), None)
    assert_type(item.addExpectedOutputFiles(UserList(['a', 'b']), tag='typing_support', own=False), None)
    assert_type(item.addOutputFiles(UserList(['a', 'b']), tag='typing_support', own=False), None)
