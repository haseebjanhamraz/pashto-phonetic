import os,runpy,tempfile,shutil
os.environ['GSETTINGS_BACKEND']='memory'
from gi.repository import Gio,GLib
from pathlib import Path
import registry as reg
configure=runpy.run_path('pashto-gnome')['configure']
s=Gio.Settings.new('org.gnome.desktop.input-sources')
gb,pk,ib,old,new=('xkb','gb'),('xkb','pk'),('ibus','test'),('xkb','custom'),('xkb','pashto_phonetic')
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp)
    (root/'rules').mkdir()
    (root/'symbols').mkdir()
    slot=root/'symbols/custom'
    slot.symlink_to('pashto_phonetic')
    flag=root/'legacy'
    path=root/'rules/evdev.xml'
    orig=(reg.ROOT/'rules/evdev.xml').read_bytes().replace(reg.ENTRY,b'')
    path.write_bytes(orig)
    def go(action): reg.update(action,root,flag)
    go('configure')
    assert not os.path.lexists(slot) and flag.exists()
    go('configure')
    assert path.read_bytes().count(reg.ENTRY)==1
    path.write_bytes(orig)
    go('triggered')
    matches=reg.ET.parse(path).findall("./layoutList/layout/configItem[name='pashto_phonetic']")
    assert len(matches)==1 and matches[0].findtext('description')=='Pashto (Phonetic)'
    go('remove')
    assert path.read_bytes()==orig and not flag.exists()
    slot.write_text('unrelated')
    go('configure');go('remove')
    assert slot.read_text()=='unrelated' and not flag.exists()
    for i,(before,legacy,prior,expected) in enumerate([
        ([gb,pk,old],True,True,[gb,pk,new]),([gb,old,ib,new],True,False,[gb,new,ib]),
        ([gb,pk],False,False,[gb,pk,new]),([gb,old],False,False,[gb,old,new]),
        ([gb,pk],True,True,[gb,pk]),([gb,new],False,False,[gb,new])]):
        d=root/str(i)
        d.mkdir()
        if prior: (d/'configured').touch()
        def write(data): s.set_value('sources',GLib.Variant('a(ss)',data))
        def read(): return s.get_value('sources').unpack()
        write(before)
        configure(s,d,'auto',legacy)
        assert read()==expected
        write([gb])
        configure(s,d,'auto',legacy)
        assert read()==[gb]
    configure(s,d,'enable',False)
    assert read()==[gb,new]
    configure(s,d,'disable',False)
    assert read()==[gb]
print('Registry, refresh, removal, GNOME migration and opt-out checks passed.')
