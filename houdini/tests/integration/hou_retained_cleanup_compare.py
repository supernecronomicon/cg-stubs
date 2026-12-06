"""Compare retained hou cleanup declarations without loading candidate or SDK code."""
from __future__ import annotations
import argparse,ast,hashlib,json
from pathlib import Path

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def declaration_groups(text):
    groups={}
    def add(key,value):
        groups.setdefault(key,[]).append(value)
    def walk(body,owner):
        for node in body:
            if isinstance(node,ast.ClassDef):
                name='.'.join((*owner,node.name));add('class:'+name,{'bases':[ast.dump(v,include_attributes=False)for v in node.bases],'keywords':[ast.dump(v,include_attributes=False)for v in node.keywords],'decorators':[ast.dump(v,include_attributes=False)for v in node.decorator_list]});walk(node.body,(*owner,node.name))
            elif isinstance(node,(ast.FunctionDef,ast.AsyncFunctionDef)):
                name='.'.join((*owner,node.name));add('function:'+name,{'kind':type(node).__name__,'args':ast.dump(node.args,include_attributes=False),'returns':ast.dump(node.returns,include_attributes=False)if node.returns else None,'decorators':[ast.dump(v,include_attributes=False)for v in node.decorator_list],'type_params':[ast.dump(v,include_attributes=False)for v in node.type_params]})
            elif isinstance(node,ast.AnnAssign):
                name='.'.join((*owner,ast.unparse(node.target)));add('annotation:'+name,ast.dump(node,include_attributes=False))
            elif isinstance(node,ast.Assign):
                name='.'.join((*owner,','.join(ast.unparse(t)for t in node.targets)));add('assignment:'+name,ast.dump(node,include_attributes=False))
    walk(ast.parse(text).body,());return groups

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('candidate',type=Path);parser.add_argument('shipped',type=Path);parser.add_argument('output',type=Path);args=parser.parse_args();a=declaration_groups(args.candidate.read_text());b=declaration_groups(args.shipped.read_text());shared=a.keys()&b.keys();same=sorted(k for k in shared if a[k]==b[k]);changed=sorted(k for k in shared if a[k]!=b[k]);added=sorted(a.keys()-b.keys());missing=sorted(b.keys()-a.keys());out={'complete':True,'candidate_sha256':digest(args.candidate),'shipped_sha256':digest(args.shipped),'candidate_declaration_groups':len(a),'shipped_declaration_groups':len(b),'same_groups':len(same),'changed_groups':len(changed),'added_groups':len(added),'missing_groups':len(missing),'changed':{k:{'candidate':a[k],'shipped':b[k]}for k in changed},'added':{k:a[k]for k in added},'missing':{k:b[k]for k in missing},'exercise_sha256':digest(Path(__file__)),'SDK_imports':0,'limits':['AST declaration groups include class/function/annotated and assigned cells, not unique runtime public owners. Imports, docstrings and function bodies are outside this contract comparison.','Differences are candidates for disposition; this comparison approves no shipped bytes, new annotation credit or installed validation.']};assert len(same)+len(changed)+len(added)==len(a)and len(same)+len(changed)+len(missing)==len(b);assert not args.output.exists();args.output.write_text(json.dumps(out,indent=2)+'\n');print(json.dumps({k:v for k,v in out.items()if not isinstance(v,(dict,list))}))
if __name__=='__main__':main()
