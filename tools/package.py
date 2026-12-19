"""Build and audit the installable ZIP, with no network calls."""
import argparse
import hashlib
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT=Path(__file__).resolve().parents[1]
ADDON=ROOT/'script.tiredeye'

def package(out):
    manifest=ET.parse(ADDON/'addon.xml').getroot()
    assert manifest.attrib['id']==ADDON.name
    assert {e.attrib['addon'] for e in manifest.findall('requires/import')}=={'xbmc.python','script.module.pil'}
    expected={'addon.xml','context.py','default.py','service.py','renderer.py','icon.png','fanart.jpg','waiting.png','LICENSE.txt'}
    files=[]
    for p in sorted(ADDON.rglob('*')):
        if not p.is_file():continue
        rel=p.relative_to(ADDON)
        if rel.name not in expected and not (rel.parts[0]=='resources' and p.suffix in {'.py','.xml','.po','.ttf','.txt','.png','.jpg'}):continue
        assert not p.is_symlink()
        if p.suffix=='.py':
            body=p.read_text()
            assert all(x not in body for x in ('/home/','script.focusplotlab','home.arpa','192.168.'))
            compile(body,str(rel),'exec')
        files.append(p)
    assert expected<={p.name for p in files}
    for e in manifest.findall(".//item[@library]"):
        assert ADDON/e.get('library') in files,e.get('library')
    for e in manifest.findall(".//assets/*"):
        assert ADDON/e.text in files,e.text
    out.mkdir(parents=True,exist_ok=True)
    dst=out/f"{ADDON.name}-{manifest.attrib['version']}.zip"
    with ZipFile(dst,'w',compression=ZIP_DEFLATED) as z:
        for p in files:
            entry=ZipInfo(p.relative_to(ADDON.parent).as_posix(), date_time=(1980,1,1,0,0,0))
            entry.compress_type=ZIP_DEFLATED
            entry.external_attr=0o100644<<16
            z.writestr(entry,p.read_bytes())
    with ZipFile(dst) as z:
        assert not z.testzip()
        assert len(set(z.namelist()))==len(files)
        for p in files:assert z.read(p.relative_to(ADDON.parent).as_posix())==p.read_bytes()
    return dst
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--output',type=Path,default=ROOT/'dist')
    result=package(p.parse_args().output)
    digest=hashlib.sha256(result.read_bytes()).hexdigest()
    result.with_suffix('.zip.sha256').write_text(f'{digest}  {result.name}\n')
    print(f'{digest}  {result}')
