#!/usr/bin/env python3
"""Idempotently wire game/index.html to pre-rendered batch story audio.

Adds:
  - curStoryIdx / curAudio state
  - stopAudio() helper (stops both HTML5 <audio> and window.speechSynthesis)
  - playStoryAudio(rate) that tries ../audio/stories/gandalf/day_XX.mp3
    and cleanly falls back to browser speechSynthesis when missing/unreachable
  - subtle #st-status badge next to #st-voice
"""

from __future__ import annotations

import sys
from pathlib import Path

TARGET = Path(__file__).resolve().parent.parent / "game" / "index.html"

REPLACEMENTS = [
    (
        '<select id="st-voice" aria-label="Gandalf voice"></select>',
        '<select id="st-voice" aria-label="Gandalf voice"></select>'
        '<span id="st-status" style="font-size:12px;opacity:.78;margin-left:6px"></span>',
    ),
    (
        'let S,mode,hero,foeHp,cur,move,used={},roomUsed={},onNext,lastEs="",curStoryPlain="",activePeekKey="",activePeekStep=0;',
        'let S,mode,hero,foeHp,cur,move,used={},roomUsed={},onNext,lastEs="",curStoryPlain="",curStoryIdx=0,curAudio=null,activePeekKey="",activePeekStep=0;',
    ),
    (
        'function speakText(txt,rate=0.95,opts={}){',
        'function setStoryStatus(t){const el=$("st-status");if(el)el.textContent=t||""}\n'
        'function stopAudio(){\n'
        '  if(curAudio){try{curAudio.onended=null;curAudio.onerror=null;curAudio.pause();curAudio.currentTime=0}catch(e){}curAudio=null}\n'
        '  window.speechSynthesis?.cancel();\n'
        '}\n'
        'function storyAudioUrl(idx){\n'
        '  return "../audio/stories/gandalf/day_"+String((idx|0)+1).padStart(2,"0")+".mp3";\n'
        '}\n'
        'function playStoryAudio(rate=0.78){\n'
        '  stopAudio();\n'
        '  if(!curStoryPlain)return false;\n'
        '  const a=new Audio(storyAudioUrl(curStoryIdx));\n'
        '  a.playbackRate=rate<=0.6?0.72:1.0;\n'
        '  if("preservesPitch" in a)a.preservesPitch=true;\n'
        '  if("webkitPreservesPitch" in a)a.webkitPreservesPitch=true;\n'
        '  if("mozPreservesPitch" in a)a.mozPreservesPitch=true;\n'
        '  curAudio=a;\n'
        '  const fallback=()=>{\n'
        '    if(curAudio!==a)return;\n'
        '    curAudio=null;\n'
        '    setStoryStatus("browser voice");\n'
        '    speakText(curStoryPlain,rate,{pitch:0.5,wizard:true});\n'
        '  };\n'
        '  a.onplaying=()=>{if(curAudio===a)setStoryStatus("🎙 Gandalf")};\n'
        '  a.onended=()=>{if(curAudio===a)curAudio=null};\n'
        '  a.onerror=fallback;\n'
        '  const p=a.play();\n'
        '  if(p&&typeof p.catch==="function")p.catch(fallback);\n'
        '  return true;\n'
        '}\n'
        'function speakText(txt,rate=0.95,opts={}){\n'
        '  stopAudio();',
    ),
    (
        '  y.cancel();const u=new SpeechSynthesisUtterance(txt);',
        '  const u=new SpeechSynthesisUtterance(txt);',
    ),
    (
        'function renderStory(n){\n  const raw=DAY_STORIES[n%NUM_DAYS]||"";',
        'function renderStory(n){\n  curStoryIdx=n%NUM_DAYS;\n  setStoryStatus("");\n  const raw=DAY_STORIES[curStoryIdx]||"";',
    ),
    (
        '$("st-play").onclick=()=>speakText(curStoryPlain,0.78,{pitch:0.5,wizard:true});\n'
        '$("st-slow").onclick=()=>speakText(curStoryPlain,0.52,{pitch:0.5,wizard:true});\n'
        '$("st-stop").onclick=()=>window.speechSynthesis?.cancel();\n'
        '$("done").onclick=()=>{window.speechSynthesis?.cancel();',
        '$("st-play").onclick=()=>playStoryAudio(0.78);\n'
        '$("st-slow").onclick=()=>playStoryAudio(0.52);\n'
        '$("st-stop").onclick=()=>stopAudio();\n'
        '$("done").onclick=()=>{stopAudio();',
    ),
    (
        'disarm();window.speechSynthesis?.cancel();used={};',
        'disarm();stopAudio();used={};',
    ),
]


def main() -> int:
    html_path = Path(sys.argv[1]) if len(sys.argv) > 1 else TARGET
    html = html_path.read_text(encoding="utf-8")
    if "function playStoryAudio(" in html:
        print(f"Already patched: {html_path}")
        return 0
    for i, (old, new) in enumerate(REPLACEMENTS, 1):
        count = html.count(old)
        if count != 1:
            raise SystemExit(f"Patch step {i} expected 1 match, found {count}: {old[:70]!r}")
        html = html.replace(old, new, 1)
    html_path.write_text(html, encoding="utf-8")
    print(f"Patched successfully: {html_path} ({len(html)} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
