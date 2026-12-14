import shutil
import subprocess
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.skipif(shutil.which("node") is None, reason="Node.js is required for browser voice helper tests")
def test_node_voice_language_selection_and_missing_local_voice_note():
    script = r"""
const assert = require('node:assert/strict');
const voice = require('./web/voice.js');
assert.equal(voice.chooseVoice([{lang:'hi-IN',localService:true}], 'hi').lang, 'hi-IN');
assert.equal(voice.chooseVoice([{lang:'hi-IN',localService:true}], 'hi').voice.lang, 'hi-IN');
assert.equal(voice.chooseVoice([{lang:'ur-PK',localService:false}], 'ur').voice, null);
let note = '';
global.speechSynthesis = {getVoices:()=>[], speak:()=>{}};
global.SpeechSynthesisUtterance = function(text){this.text=text};
assert.equal(voice.speak('hello','ur',message=>note=message), false);
assert.ok(note.length > 0);
"""
    result = subprocess.run(["node", "-e", script], cwd=ROOT, capture_output=True, text=True, check=False)
    assert result.returncode == 0, result.stderr


@pytest.mark.skipif(shutil.which("node") is None, reason="Node.js is required to check browser translations")
def test_node_checks_static_ui_labels_exist_for_each_language_and_no_question_mark_placeholders():
    script = r"""
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const html = fs.readFileSync('web/index.html', 'utf8');
const begin = html.indexOf('const copy =');
const end = html.indexOf('const fieldLabels', begin);
const dictionaries = vm.runInNewContext(html.slice(begin, end) + ';({copy,extraCopy})');
const keys = [...html.matchAll(/data-i18n="([^"]+)"/g)].map(match => match[1]);
for (const lang of ['en','hi','ur']) {
  for (const key of keys) {
    const value = dictionaries.copy[lang][key] ?? dictionaries.extraCopy[lang][key];
    assert.ok(value, `${lang} is missing ${key}`);
    assert.ok(!value.includes('????'), `${lang}.${key} is a placeholder`);
  }
}
"""
    result = subprocess.run(["node", "-e", script], cwd=ROOT, capture_output=True, text=True, check=False)
    assert result.returncode == 0, result.stderr
