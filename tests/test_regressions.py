"""Regression checks of supplied helpers, runnable before learner TODOs."""
from dataclasses import replace
from hashlib import sha256
from pathlib import Path
import re
import pytest

from lib.fixtures import cp2, to_event
from lib.hashing import manifest_errors
from lib.paths import ROOT

def test_delivery_note_changes_business_payload():
    raw,_=cp2('replay');event=to_event(raw[0])
    changed=replace(event,delivery_note='Ghi chú đã thay đổi')
    assert changed.key==event.key and changed.payload!=event.payload

def test_receipt_metadata_does_not_change_business_payload():
    raw,_=cp2('replay');event=to_event(raw[0])
    assert replace(event,ingest_id='another-receipt').payload==event.payload

def make_manifest(folder):
    folder.mkdir(parents=True,exist_ok=True)
    protected=folder/'protected.txt';protected.write_text('original',encoding='utf-8')
    entry=sha256(protected.read_bytes()).hexdigest()+'  protected.txt'
    manifest=folder/'FROZEN.sha256';manifest.write_text(entry+'\n',encoding='utf-8')
    assert not manifest_errors(folder,manifest)
    return manifest,protected,entry

@pytest.mark.parametrize('kind', ['empty','malformed','duplicate','case-duplicate',
    'absolute','parent','backslash','drive','non-normalized','changed','missing'])
def test_manifest_rejects_corruption(tmp_path,kind):
    manifest,protected,entry=make_manifest(tmp_path)
    if kind=='empty':manifest.write_text('',encoding='utf-8')
    elif kind=='malformed':manifest.write_text('not a hash  protected.txt\n',encoding='utf-8')
    elif kind=='duplicate':manifest.write_text(entry+'\n'+entry+'\n',encoding='utf-8')
    elif kind=='case-duplicate':manifest.write_text(entry+'\n'+entry.replace('protected.txt','PROTECTED.TXT')+'\n',encoding='utf-8')
    elif kind in ('absolute','parent','backslash','drive','non-normalized'):
        relative={'absolute':'/protected.txt','parent':'../protected.txt',
                  'backslash':'folder'+chr(92)+'protected.txt','drive':'C:/protected.txt',
                  'non-normalized':'./protected.txt'}[kind]
        manifest.write_text('0'*64+'  '+relative+'\n',encoding='utf-8')
    elif kind=='changed':protected.write_text('modified',encoding='utf-8')
    elif kind=='missing':protected.unlink()
    assert manifest_errors(tmp_path,manifest)

def test_manifest_rejects_missing_and_non_utf8_manifest(tmp_path):
    manifest=tmp_path/'FROZEN.sha256'
    assert manifest_errors(tmp_path,manifest)
    manifest.write_bytes(b'\xff')
    assert manifest_errors(tmp_path,manifest)

def test_external_trusted_manifest_detects_omitted_entry(tmp_path):
    submitted=tmp_path/'submitted'
    manifest,protected,entry=make_manifest(submitted)
    extra=submitted/'second.txt';extra.write_text('second',encoding='utf-8')
    extra_entry=sha256(extra.read_bytes()).hexdigest()+'  second.txt'
    trusted=tmp_path/'trusted/FROZEN.sha256';trusted.parent.mkdir()
    trusted.write_text(entry+'\n'+extra_entry+'\n',encoding='utf-8')
    # The submitted inventory is not an authority for itself. The instructor's
    # external copy still requires both entries and detects the altered index.
    assert any('đã thay đổi' in issue for issue in manifest_errors(submitted,trusted,base=True))

def test_release_manifests_match():
    assert not manifest_errors(ROOT,ROOT/'FROZEN.sha256')
    assert not manifest_errors(ROOT,ROOT/'data/SHA256SUMS')

def test_html_rendering_resources_are_local():
    for name in ('huong-dan-hoc-vien-ngay-20.html','timer-lab-20.html'):
        text=(ROOT/'docs/lab'/name).read_text(encoding='utf-8')
        assert not re.search(r'<(?:link|script|img)[^>]+(?:src|href)=["\']https?://',text)
