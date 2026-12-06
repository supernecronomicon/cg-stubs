from typing import assert_type
import pdg.types.schedulers.tbdeadline as deadline
import pdg.types.utils.sql as sql

deadline.tbut.appendJobFrameRange
deadline.tbut.callDeadlineCommand
deadline.tbut.executeScript
deadline.tbut.failJob
deadline.tbut.failJobs
deadline.tbut.getDeadlineCommand
deadline.tbut.getDeadlineCommandProc
deadline.tbut.getJobTaskInfo
deadline.tbut.printLog
deadline.tbut.setJobExtraInfoKeyValue
sql.pdg_utils.addItemFromSerialized
sql.pdg_utils.common_path_part
sql.pdg_utils.expand_vars
sql.pdg_utils.format_results
sql.pdg_utils.get_result_data_tag
sql.pdg_utils.get_result_viewer
sql.pdg_utils.make_glob_pattern
sql.pdg_utils.natural_sort_key
sql.pdg_utils.parmAttribName
sql.pdg_utils.parseDatalayerServerAddr
sql.pdg_utils.parseEnvDefinition
sql.pdg_utils.parseEnvironmentFile
sql.pdg_utils.print_headless
sql.pdg_utils.read_file
sql.pdg_utils.setMultiParameter
sql.pdg_utils.setParmOnItem

assert_type(deadline.tbut.getDeadlineCommand(), str)
assert_type(sql.pdg_utils.natural_sort_key("item2"), tuple[int | str, ...])
