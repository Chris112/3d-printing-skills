"""Restore input mesh coordinate precision after a verified slicer round trip.

Only permits identical triangle indexing and <0.0001 mm world-coordinate drift.
Keeps the sliced component transforms, settings and G-code byte-for-byte.
Usage: preserve_mesh_precision.py unsliced.3mf sliced.3mf report.json
"""
import hashlib,json,sys,zipfile,xml.etree.ElementTree as E
from pathlib import Path
import numpy as np
C='{http://schemas.microsoft.com/3dmanufacturing/core/2015/02}';P='{http://schemas.microsoft.com/3dmanufacturing/production/2015/06}'

def matrix(s):
 m=np.eye(4)
 if s:m[:,:3]=np.array(s.split(),float).reshape(4,3)
 return m

def read(path):
 with zipfile.ZipFile(path) as z:files={n:z.read(n) for n in z.namelist()}
 roots={n:E.fromstring(d) for n,d in files.items() if n.endswith('.model')}
 root=roots['3D/3dmodel.model'];items=root.findall(C+'build/'+C+'item')
 if len(items)!=1:raise ValueError('precision restoration supports exactly one build instance')
 item=items[0];parent=root.find(C+'resources/'+C+f"object[@id='{item.get('objectid')}']");out={}
 for component in parent.findall(C+'components/'+C+'component'):
  filename=component.get(P+'path').lstrip('/');oid=component.get('objectid')
  obj=roots[filename].find(C+'resources/'+C+f"object[@id='{oid}']");mesh=obj.find(C+'mesh')
  v=np.array([[float(e.get(k)) for k in 'xyz'] for e in mesh.findall(C+'vertices/'+C+'vertex')])
  f=np.array([[int(e.get(k)) for k in ('v1','v2','v3')] for e in mesh.findall(C+'triangles/'+C+'triangle')])
  transform=matrix(component.get('transform'))@matrix(item.get('transform'))
  out[(filename,oid)]=(v,f,transform,mesh)
 return files,roots,out

def restore(source,sliced,report_path):
 source_files,source_roots,src=read(source);files,roots,dest=read(sliced)
 if src.keys()!=dest.keys():raise ValueError('slicer changed the mesh object inventory')
 before={n:hashlib.sha256(d).hexdigest() for n,d in files.items() if n.endswith('.gcode')}
 reports=[]
 for key,(v,f,t,mesh) in dest.items():
  sv,sf,st,_=src[key]
  if not np.array_equal(f,sf):raise ValueError(f'{key}: slicer changed triangle indices')
  expected=np.c_[sv,np.ones(len(sv))]@st;observed=np.c_[v,np.ones(len(v))]@t
  delta=float(np.max(np.linalg.norm(expected[:,:3]-observed[:,:3],axis=1)))
  if delta>0.0001:raise ValueError(f'{key}: slicer changed positions by {delta} mm')
  local=expected@np.linalg.inv(t)
  # Round-trip error from re-centering is bounded as well.
  if np.max(np.abs((local@t)-expected))>1e-10:raise ValueError('unstable component transform')
  vertices=mesh.find(C+'vertices')
  for element,point in zip(vertices,local):
   for k,value in zip('xyz',point):element.set(k,format(float(value),'.17g'))
  reports.append({'object':key[1],'triangles':len(f),'max_slicer_drift_mm':delta})
 E.register_namespace('',C[1:-1]);E.register_namespace('p',P[1:-1]);E.register_namespace('BambuStudio','http://schemas.bambulab.com/package/2021')
 changed={key[0] for key in dest}
 for filename in changed:files[filename]=E.tostring(roots[filename],encoding='utf-8',xml_declaration=True)
 after={n:hashlib.sha256(d).hexdigest() for n,d in files.items() if n.endswith('.gcode')}
 if not before or before!=after:raise ValueError('G-code missing or changed')
 temp=Path(sliced).with_suffix('.precision.tmp')
 with zipfile.ZipFile(temp,'w',zipfile.ZIP_DEFLATED) as z:
  for n,d in files.items():z.writestr(n,d)
 temp.replace(sliced)
 report={'parts':reports,'gcode_sha256':after,'gcode_unchanged':True}
 Path(report_path).write_text(json.dumps(report,indent=2));return report

if __name__=='__main__':print(json.dumps(restore(*sys.argv[1:4]),indent=2))
