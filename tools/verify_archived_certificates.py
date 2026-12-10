#!/usr/bin/env python3
"""Verify immutable archived inputs without installing a numerical solver."""
import argparse, hashlib, json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]

def verify_archive(root):
    source = root/'more31'/'source'
    sys.path.insert(0,str(source))
    from certify import verify
    base = root/'more31'; folder = base/'results'/'certificates'
    manifest = json.loads((root/'reference'/'original_sha256.json').read_text())
    expected = {k:v for k,v in manifest.items() if k.startswith('results/certificates/') and k.endswith('.json')}
    files = {p.relative_to(base).as_posix():p for p in folder.glob('*.json')}
    if len(expected)!=49 or set(expected)!=set(files):
        raise ValueError('certificate inventory differs from original manifest')
    results=[]
    for name,p in sorted(files.items()):
        if hashlib.sha256(p.read_bytes()).hexdigest()!=expected[name]:
            raise ValueError('certificate hash mismatch: '+name)
        results.append({'file':name,**verify(json.loads(p.read_text()))})
    return {'scope':'archived certificates only; no empirical rerun', 'verified':len(results),'certificates':results}

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--root',type=Path,default=ROOT); p.add_argument('--output',type=Path); a=p.parse_args()
    result=verify_archive(a.root.resolve()); s=json.dumps(result,indent=2)+'\n'
    if a.output: a.output.parent.mkdir(parents=True,exist_ok=True); a.output.write_text(s)
    print(s,end='')
if __name__=='__main__': main()
