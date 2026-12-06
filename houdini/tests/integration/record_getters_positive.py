import pdg.job.callbackserver as events
import xmlrpc.client
from collections.abc import Mapping, Sequence
from typing import assert_type

def record_0(value: events.SuccessEvent) -> None:
    assert_type(value.__getnewargs__(), tuple[int | str, int, float, str])
    assert_type(events.SuccessEvent.__new__(events.SuccessEvent, 101, 102, 3.25, 'sample-4'), events.SuccessEvent)
    assert_type(value.__replace__(**{}), events.SuccessEvent)

def record_1(value: events.CanceledEvent) -> None:
    assert_type(value.__getnewargs__(), tuple[int | str, int, str])
    assert_type(events.CanceledEvent.__new__(events.CanceledEvent, 101, 102, 'sample-3'), events.CanceledEvent)
    assert_type(value.__replace__(**{}), events.CanceledEvent)

def record_2(value: events.FailedEvent) -> None:
    assert_type(value.__getnewargs__(), tuple[int | str, int, str])
    assert_type(events.FailedEvent.__new__(events.FailedEvent, 101, 102, 'sample-3'), events.FailedEvent)
    assert_type(value.__replace__(**{}), events.FailedEvent)

def record_3(value: events.KeepaliveEvent) -> None:
    assert_type(value.__getnewargs__(), tuple[int | str, str])
    assert_type(events.KeepaliveEvent.__new__(events.KeepaliveEvent, 101, 'sample-2'), events.KeepaliveEvent)
    assert_type(value.__replace__(**{}), events.KeepaliveEvent)

def record_4(value: events.StartCookEvent) -> None:
    assert_type(value.__getnewargs__(), tuple[int | str, int, str])
    assert_type(events.StartCookEvent.__new__(events.StartCookEvent, 101, 102, 'sample-3'), events.StartCookEvent)
    assert_type(value.__replace__(**{}), events.StartCookEvent)

def record_5(value: events.SharedServerStartedEvent) -> None:
    assert_type(value.__getnewargs__(), tuple[Mapping[str, str | int], str])
    assert_type(events.SharedServerStartedEvent.__new__(events.SharedServerStartedEvent, {'key': 'sample-10'}, 'sample-2'), events.SharedServerStartedEvent)
    assert_type(value.__replace__(**{}), events.SharedServerStartedEvent)

def record_6(value: events.IsWorkItemReadyEvent) -> None:
    assert_type(value.__getnewargs__(), tuple[int | str, int])
    assert_type(events.IsWorkItemReadyEvent.__new__(events.IsWorkItemReadyEvent, 101, 102), events.IsWorkItemReadyEvent)
    assert_type(value.__replace__(**{}), events.IsWorkItemReadyEvent)

def record_7(value: events.AddSubItemBatchEvent) -> None:
    assert_type(value.__getnewargs__(), tuple[int | str])
    assert_type(events.AddSubItemBatchEvent.__new__(events.AddSubItemBatchEvent, 101), events.AddSubItemBatchEvent)
    assert_type(value.__replace__(**{}), events.AddSubItemBatchEvent)

def record_8(value: events.ReleaseJobSlotsEvent) -> None:
    assert_type(value.__getnewargs__(), tuple[int | str, str])
    assert_type(events.ReleaseJobSlotsEvent.__new__(events.ReleaseJobSlotsEvent, 101, 'sample-2'), events.ReleaseJobSlotsEvent)
    assert_type(value.__replace__(**{}), events.ReleaseJobSlotsEvent)

def record_9(value: events.AcquireJobSlotsEvent) -> None:
    assert_type(value.__getnewargs__(), tuple[int | str, str])
    assert_type(events.AcquireJobSlotsEvent.__new__(events.AcquireJobSlotsEvent, 101, 'sample-2'), events.AcquireJobSlotsEvent)
    assert_type(value.__replace__(**{}), events.AcquireJobSlotsEvent)

def record_10(value: events.GetWorkItemJSONEvent) -> None:
    assert_type(value.__getnewargs__(), tuple[int | str, int])
    assert_type(events.GetWorkItemJSONEvent.__new__(events.GetWorkItemJSONEvent, 101, 102), events.GetWorkItemJSONEvent)
    assert_type(value.__replace__(**{}), events.GetWorkItemJSONEvent)

def record_11(value: events.ResultDataEvent) -> None:
    assert_type(value.__getnewargs__(), tuple[int | str, int, bytes, str, int, str])
    assert_type(events.ResultDataEvent.__new__(events.ResultDataEvent, 101, 102, b'blob-3', 'sample-4', 105, 'sample-6'), events.ResultDataEvent)
    assert_type(value.__replace__(**{}), events.ResultDataEvent)

def record_12(value: events.ResultDataArrayEvent) -> None:
    assert_type(value.__getnewargs__(), tuple[int | str, int, list[bytes], Sequence[str], Sequence[int], str])
    assert_type(events.ResultDataArrayEvent.__new__(events.ResultDataArrayEvent, 101, 102, [b'blob-30'], ['sample-40'], [150], 'sample-6'), events.ResultDataArrayEvent)
    assert_type(value.__replace__(**{}), events.ResultDataArrayEvent)

def record_13(value: events.WriteAttrEvent) -> None:
    assert_type(value.__getnewargs__(), tuple[int | str, str, Sequence[str | int | float], str])
    assert_type(events.WriteAttrEvent.__new__(events.WriteAttrEvent, 101, 'sample-2', ['sample-30'], 'sample-4'), events.WriteAttrEvent)
    assert_type(value.__replace__(**{}), events.WriteAttrEvent)

def record_14(value: events.SetStringAttribArrayEvent) -> None:
    assert_type(value.__getnewargs__(), tuple[int | str, int, str, Sequence[str], str])
    assert_type(events.SetStringAttribArrayEvent.__new__(events.SetStringAttribArrayEvent, 101, 102, 'sample-3', ['sample-40'], 'sample-5'), events.SetStringAttribArrayEvent)
    assert_type(value.__replace__(**{}), events.SetStringAttribArrayEvent)

def record_15(value: events.SetIntAttribArrayEvent) -> None:
    assert_type(value.__getnewargs__(), tuple[int | str, int, str, Sequence[int], str])
    assert_type(events.SetIntAttribArrayEvent.__new__(events.SetIntAttribArrayEvent, 101, 102, 'sample-3', [140], 'sample-5'), events.SetIntAttribArrayEvent)
    assert_type(value.__replace__(**{}), events.SetIntAttribArrayEvent)

def record_16(value: events.SetFloatAttribArrayEvent) -> None:
    assert_type(value.__getnewargs__(), tuple[int | str, int, str, Sequence[float], str])
    assert_type(events.SetFloatAttribArrayEvent.__new__(events.SetFloatAttribArrayEvent, 101, 102, 'sample-3', [40.25], 'sample-5'), events.SetFloatAttribArrayEvent)
    assert_type(value.__replace__(**{}), events.SetFloatAttribArrayEvent)

def record_17(value: events.SetFileAttribArrayEvent) -> None:
    assert_type(value.__getnewargs__(), tuple[int | str, int, str, Sequence[Sequence[str | int | bool]], str])
    assert_type(events.SetFileAttribArrayEvent.__new__(events.SetFileAttribArrayEvent, 101, 102, 'sample-3', [['sample-400']], 'sample-5'), events.SetFileAttribArrayEvent)
    assert_type(value.__replace__(**{}), events.SetFileAttribArrayEvent)

def record_18(value: events.SetDictAttribArrayEvent) -> None:
    assert_type(value.__getnewargs__(), tuple[int | str, int, str, Sequence[str], str])
    assert_type(events.SetDictAttribArrayEvent.__new__(events.SetDictAttribArrayEvent, 101, 102, 'sample-3', ['sample-40'], 'sample-5'), events.SetDictAttribArrayEvent)
    assert_type(value.__replace__(**{}), events.SetDictAttribArrayEvent)

def record_19(value: events.SetStringAttribEvent) -> None:
    assert_type(value.__getnewargs__(), tuple[int | str, int, str, str, int, str])
    assert_type(events.SetStringAttribEvent.__new__(events.SetStringAttribEvent, 101, 102, 'sample-3', 'sample-4', 105, 'sample-6'), events.SetStringAttribEvent)
    assert_type(value.__replace__(**{}), events.SetStringAttribEvent)

def record_20(value: events.SetIntAttribEvent) -> None:
    assert_type(value.__getnewargs__(), tuple[int | str, int, str, int, int, str])
    assert_type(events.SetIntAttribEvent.__new__(events.SetIntAttribEvent, 101, 102, 'sample-3', 104, 105, 'sample-6'), events.SetIntAttribEvent)
    assert_type(value.__replace__(**{}), events.SetIntAttribEvent)

def record_21(value: events.SetFloatAttribEvent) -> None:
    assert_type(value.__getnewargs__(), tuple[int | str, int, str, float, int, str])
    assert_type(events.SetFloatAttribEvent.__new__(events.SetFloatAttribEvent, 101, 102, 'sample-3', 4.25, 105, 'sample-6'), events.SetFloatAttribEvent)
    assert_type(value.__replace__(**{}), events.SetFloatAttribEvent)

def record_22(value: events.SetFileAttribEvent) -> None:
    assert_type(value.__getnewargs__(), tuple[int | str, int, str, Sequence[str | int | bool], int, str])
    assert_type(events.SetFileAttribEvent.__new__(events.SetFileAttribEvent, 101, 102, 'sample-3', ['sample-40'], 105, 'sample-6'), events.SetFileAttribEvent)
    assert_type(value.__replace__(**{}), events.SetFileAttribEvent)

def record_23(value: events.SetDictAttribEvent) -> None:
    assert_type(value.__getnewargs__(), tuple[int | str, int, str, str, int, str])
    assert_type(events.SetDictAttribEvent.__new__(events.SetDictAttribEvent, 101, 102, 'sample-3', 'sample-4', 105, 'sample-6'), events.SetDictAttribEvent)
    assert_type(value.__replace__(**{}), events.SetDictAttribEvent)

def record_24(value: events.SetPyObjectAttribEvent) -> None:
    assert_type(value.__getnewargs__(), tuple[int | str, int, str, str | xmlrpc.client.Binary, str])
    assert_type(events.SetPyObjectAttribEvent.__new__(events.SetPyObjectAttribEvent, 101, 102, 'sample-3', 'sample-4', 'sample-5'), events.SetPyObjectAttribEvent)
    assert_type(value.__replace__(**{}), events.SetPyObjectAttribEvent)

def record_25(value: events.SetCustomStateEvent) -> None:
    assert_type(value.__getnewargs__(), tuple[int | str, int, str, str])
    assert_type(events.SetCustomStateEvent.__new__(events.SetCustomStateEvent, 101, 102, 'sample-3', 'sample-4'), events.SetCustomStateEvent)
    assert_type(value.__replace__(**{}), events.SetCustomStateEvent)

def record_26(value: events.SetCookPercentEvent) -> None:
    assert_type(value.__getnewargs__(), tuple[int | str, int, float, str])
    assert_type(events.SetCookPercentEvent.__new__(events.SetCookPercentEvent, 101, 102, 3.25, 'sample-4'), events.SetCookPercentEvent)
    assert_type(value.__replace__(**{}), events.SetCookPercentEvent)

def record_27(value: events.AppendLogEvent) -> None:
    assert_type(value.__getnewargs__(), tuple[int | str, int, str, int, str])
    assert_type(events.AppendLogEvent.__new__(events.AppendLogEvent, 101, 102, 'sample-3', 104, 'sample-5'), events.AppendLogEvent)
    assert_type(value.__replace__(**{}), events.AppendLogEvent)

def record_28(value: events.InvalidateCacheEvent) -> None:
    assert_type(value.__getnewargs__(), tuple[int | str, int, str])
    assert_type(events.InvalidateCacheEvent.__new__(events.InvalidateCacheEvent, 101, 102, 'sample-3'), events.InvalidateCacheEvent)
    assert_type(value.__replace__(**{}), events.InvalidateCacheEvent)

def record_29(value: events.WarningEvent) -> None:
    assert_type(value.__getnewargs__(), tuple[int | str, str, str])
    assert_type(events.WarningEvent.__new__(events.WarningEvent, 101, 'sample-2', 'sample-3'), events.WarningEvent)
    assert_type(value.__replace__(**{}), events.WarningEvent)
