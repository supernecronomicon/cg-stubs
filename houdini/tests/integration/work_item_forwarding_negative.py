import pdg


def invalid(holder: pdg.WorkItemHolder) -> None:
    holder.addWorkItem(index="wrong")
