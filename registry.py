#!/usr/bin/python3
"""Manage a single, reversible registry entry. Called by dpkg only."""
import os, sys, tempfile, stat
from pathlib import Path
from xml.etree import ElementTree as ET

ID='pashto_phonetic'
ENTRY=b"""<!-- kpcybers-pashto-start -->
    <layout>
      <configItem>
        <name>pashto_phonetic</name>
        <shortDescription>ps</shortDescription>
        <description>Pashto (Phonetic)</description>
        <languageList><iso639Id>pus</iso639Id></languageList>
      </configItem>
    </layout>
    <!-- kpcybers-pashto-end -->
  """
ROOT=Path('/usr/share/X11/xkb')
FLAG=Path('/var/lib/pashto-phonetic/migrate-custom')

def registry(path, add):
    path=path.resolve(strict=True)
    raw=path.read_bytes()
    root=ET.fromstring(raw)
    names=root.findall('./layoutList/layout/configItem/name')
    count=sum(n.text==ID for n in names)
    if add and count==1 and raw.count(ENTRY)==1: return
    if not add and ENTRY not in raw: return
    if add and (count or b'kpcybers-pashto-start' in raw or raw.count(b'</layoutList>')!=1):
        sys.exit('XKB registry conflict. No change made.')
    new=(raw.replace(b'</layoutList>',ENTRY+b'</layoutList>') if add else raw.replace(ENTRY,b'',1))
    ET.fromstring(new)
    info=path.stat()
    with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as f:
        tmp=Path(f.name)
        try:
            f.write(new)
            f.flush()
            os.fchown(f.fileno(),info.st_uid,info.st_gid)
            os.fchmod(f.fileno(),stat.S_IMODE(info.st_mode))
            os.fsync(f.fileno())
            if path.read_bytes()!=raw: sys.exit('XKB registry changed concurrently.')
            os.replace(tmp,path)
        finally: tmp.unlink(missing_ok=True)

def update(action, root=ROOT, flag=FLAG):
    path=root/'rules/evdev.xml'
    slot=root/'symbols/custom'
    if action=='remove':
        if path.exists(): registry(path,False)
        flag.unlink(missing_ok=True)
        return
    registry(path,True)
    if action=='configure' and slot.is_symlink() and os.readlink(slot)==ID:
        flag.parent.mkdir(parents=True,exist_ok=True)
        flag.touch(mode=0o644)
        slot.unlink()

if __name__=='__main__':
    if sys.argv[1:] not in (['configure'],['triggered'],['remove']): sys.exit(2)
    update(sys.argv[1])
