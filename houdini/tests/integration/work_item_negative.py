import pdg


def invalid_default_item(holder: pdg.WorkItemHolder) -> None:
    holder.addWorkItem(name='invalid_probe', index='wrong')
