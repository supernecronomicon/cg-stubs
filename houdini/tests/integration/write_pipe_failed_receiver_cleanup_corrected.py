"""Dispose one exact traceback-owned failed receiver independently of call acceptance."""
import sys,types

def dispose_failed_receiver(error,constructor,receiver_type,dict_owner,dict_descriptor):
    row={'complete':False,'receiver_identified':False,'receiver_local_cleanup':False,'traceback_detached':False}
    if not isinstance(error,BaseException) or type(constructor)is not types.FunctionType or type(receiver_type)is not type or type(dict_owner)is not type:
        row['stop_reason']='unexpected_binding_type';return row
    # Caller separately pins the actual class/MRO and destructor. Never invoke an arbitrary __dict__ descriptor.
    if type(dict_descriptor)is not types.GetSetDescriptorType or dict_descriptor.__objclass__ is not dict_owner or dict_descriptor.__name__!='__dict__' or vars(dict_owner).get('__dict__')is not dict_descriptor or dict_owner not in receiver_type.__mro__:
        row['stop_reason']='unexpected_dictionary_descriptor';return row
    tb_descriptor=vars(BaseException)['__traceback__'];cursor=tb_descriptor.__get__(error,type(error));matches=[];frames=0
    while cursor is not None:
        if type(cursor)is not types.TracebackType or frames>=32:
            row['stop_reason']='traceback_bounds';return row
        frame=cursor.tb_frame;frames+=1
        if frame.f_code is constructor.__code__:
            local=frame.f_locals
            if type(frame)is not types.FrameType or type(local)is not type(sys._getframe().f_locals) or not all(type(k)is str for k in local):
                row['stop_reason']='unknown_frame_locals';return row
            receiver=local.get('self')
            if type(receiver)is not receiver_type:
                row['stop_reason']='unexpected_receiver_type';return row
            matches.append(receiver)
        cursor=cursor.tb_next
    row['matching_frames']=len(matches)
    if len(matches)!=1:
        row['stop_reason']='nonunique_constructor_frame';return row
    receiver=matches[0];local=types.GetSetDescriptorType.__get__(dict_descriptor,receiver,receiver_type)
    if type(local)is not dict or local:
        row['stop_reason']='receiver_state_not_empty';return row
    row['receiver_identified']=True
    local['_f']=None;row['receiver_local_cleanup']=True
    tb_descriptor.__set__(error,None);row['traceback_detached']=tb_descriptor.__get__(error,type(error))is None
    row['complete']=row['traceback_detached'];return row
