"""Finite in-range matrix element access with independent full tuple readbacks."""
from pathlib import Path
import hashlib,json,os,resource,signal,sys,traceback

def capture(value, depth=0):
    if type(value) in (int,float,str,bool,type(None)):
        return {"type":type(value).__name__,"value":value}
    if type(value) is tuple and depth<3:
        return {"type":"tuple","length":len(value),"items":[capture(x,depth+1)for x in value[:64]],"truncated":len(value)>64}
    return {"type":type(value).__name__,"contents_uninspected":True}

def exercise(constructors,result):
    for dim,ctor in constructors:
        flat=tuple(1.25+index*0.5 for index in range(dim*dim))
        assert flat[1]!=flat[dim]
        value=ctor(flat)
        result["setup_constructor_calls"]+=1
        result["helper_tuple_calls"]+=1
        assert value.asTuple()==flat
        expected=list(flat)
        getter=result["selected_records"][f"hou.Matrix{dim}.at"]
        setter=result["selected_records"][f"hou.Matrix{dim}.setAt"]
        for row,col in ((0,1),(dim-1,0)):
            case={"row":row,"col":col,"expected":expected[row*dim+col],"passed":False}
            getter["observations"].append(case)
            result["target_method_invocations"]+=1
            actual=value.at(row,col)
            case["observed"]=capture(actual)
            assert type(actual)is float and actual==case["expected"]
            case["passed"]=True
        for row,col,replacement in ((0,1,-7),(dim-1,0,9.75)):
            before=tuple(expected)
            case={"row":row,"col":col,"replacement":replacement,"before":before,"passed":False}
            setter["observations"].append(case)
            result["target_method_invocations"]+=1
            actual=value.setAt(row,col,replacement)
            case["return"]=capture(actual)
            assert actual is None
            expected[row*dim+col]=float(replacement)
            result["helper_tuple_calls"]+=1
            after=value.asTuple()
            case["after"]=capture(after)
            assert type(after)is tuple and len(after)==dim*dim and all(type(x)is float for x in after)
            assert after==tuple(expected)
            assert all(after[index]==before[index]for index in range(dim*dim)if index!=row*dim+col)
            result["target_method_invocations"]+=1
            readback=value.at(row,col)
            case["getter_readback"]=capture(readback)
            assert type(readback)is float and readback==float(replacement)
            case["passed"]=True
        getter["passed"]=len(getter["observations"])==2 and all(x["passed"]for x in getter["observations"])
        setter["passed"]=len(setter["observations"])==2 and all(x["passed"]for x in setter["observations"])

def main():
    resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    out=Path(sys.argv[1]);result={"complete":False,"selected_records":{f"hou.Matrix{dim}.{method}":{"passed":False,"observations":[]}for dim in(2,3,4)for method in("at","setAt")},"target_method_invocations":0,"setup_constructor_calls":0,"helper_tuple_calls":0,"newly_typed":0,"existing_signature_improvements":0,"full_public_denominator_known":False,"exercise_sha256":hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    def deadline(signum,frame):raise TimeoutError("Matrix element child deadline")
    signal.signal(signal.SIGALRM,deadline)
    try:
        signal.alarm(90)
        import hou
        for name,path,digest in (("hou","/opt/hfs22.0.508/houdini/python3.13libs/hou.py","7cab19b2ee847dedb02a3741460017fde89d5949d253ab084160eb38b975ee67"),("_hou","/opt/hfs22.0.508/houdini/python3.13libs/_hou.so","08103235261f0abc108a70503d275c5237505fe2e52376e8c196ed469b45aff8")):
            actual=Path(vars(sys.modules[name])["__file__"]).resolve()
            row={"path":str(actual),"sha256":None,"expected_path":path,"expected_sha256":digest}
            result.setdefault("actual_providers",{})[name]=row
            row["sha256"]=hashlib.sha256(actual.read_bytes()).hexdigest() if actual.is_file() else None
            assert actual==Path(path)and row["sha256"]==digest
        assert hou.applicationVersion()==(22,0,508)and sorted(os.sched_getaffinity(0))==[2,3]
        result["affinity"]=[2,3];result["is_ui_available"]=hou.isUIAvailable();assert not result["is_ui_available"]
        exercise(((2,hou.Matrix2),(3,hou.Matrix3),(4,hou.Matrix4)),result)
        assert result["target_method_invocations"]==18 and result["setup_constructor_calls"]==3 and result["helper_tuple_calls"]==9 and all(x["passed"]for x in result["selected_records"].values())
        result["complete"]=True
    except BaseException as error:
        result.update(fatal_type=type(error).__name__,traceback=traceback.format_exc())
    finally:
        signal.alarm(0)
        (out/"native.json").write_text(json.dumps(result,indent=2)+"\n")
    if not result["complete"]:sys.exit(1)

if __name__=="__main__":main()
