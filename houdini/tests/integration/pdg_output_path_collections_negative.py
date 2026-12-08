import pdg


def reject_wrong_arguments(item: pdg.WorkItem) -> None:
    item.addExpectedOutputFile(1)
    item.addExpectedOutputFiles(b'wrong')
    item.addOutputFile('actual_a', hash='wrong')
    item.addOutputFiles(1)
    item.clearExpectedOutputFiles('extra')
    item.clearOutputFiles('extra')
    item.firstOutputFileForTag(1)
    item.outputFilesForTag('typing_main', include_expected='wrong')
    item.addExpectedOutputFiles('typing_paths_probe', tag='typing_main', own=False)
    item.addOutputFiles('typing_paths_probe', tag='typing_main', own=False)
    item.addExpectedOutputFiles({1: 'wrong'})
    item.addOutputFiles({1: 'wrong'})
    item.addExpectedOutputFiles({'wrong': 'wrong'})
    item.addOutputFiles({'wrong': 'wrong'})
