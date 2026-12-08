import pdg

def reject_wrong_arguments(item: pdg.WorkItem) -> None:
    item.clearEnvironment('extra')
    item.addEnvironmentVar('TYPING_ENV_INTEGER', object())
    item.envLookup(1)
    item.hasEnvironmentVar(1)
