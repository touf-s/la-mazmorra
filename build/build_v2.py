import csv, json, os

root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
uris = json.load(open(os.path.join(root, "sprites/v2/uris.json"), encoding="utf-8"))
bg_uris = json.load(open(os.path.join(root, "sprites/v2/bg_uris.json"), encoding="utf-8"))
ci = json.load(open(os.path.join(root, "build/ci_content.json"), encoding="utf-8"))

# Read all daily words (20 per day) from words.csv
days_lines = []
with open(os.path.join(root, "game/words.csv"), encoding="utf-8-sig", newline="") as f:
    reader = csv.DictReader(f)
    for row in reader:
        w = row["word"].strip()
        d = row["definition_es"].strip()
        en = row["english"].strip()
        days_lines.append(f"{w}|{d}|{en}")

assert len(days_lines) > 0 and len(days_lines) % 20 == 0, f"Expected multiple of 20 words, got {len(days_lines)}"
assert len(days_lines) // 20 == len(ci["stories"]), (
    f"Mismatch: {len(days_lines) // 20} days in words.csv vs {len(ci['stories'])} stories in ci_content.json"
)
days_js = "\n".join(days_lines).replace("`", "\\`")

sprites_js = json.dumps(uris)
bgs_js = json.dumps(bg_uris)
stories_js = json.dumps(ci["stories"], ensure_ascii=False)
banter_js = json.dumps(ci["banter"], ensure_ascii=False)

html = f'''<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>La Mazmorra</title>
<meta name="claude:search" content="A retro pixel-art dungeon game for practising Spanish with comprehensible input, daily stories, monster banter, verb conjugation tooltips, connectors, and listening.">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Press+Start+2P&family=VT323&display=swap">
<style>
:root{{--bg:#0e171e;--panel:#17242e;--line:#3f6270;--text:#f3ecd8;--gold:#ffc857;--red:#ff5d6c;--green:#7ee081;--cyan:#6de4ff}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--text);font:22px/1.25 VT323,monospace}}
main{{max-width:640px;margin:0 auto;padding:12px}}
h1{{font:16px 'Press Start 2P',monospace;color:var(--gold);text-align:center;margin:6px 0 12px;text-shadow:2px 2px 0 #091015}}
button,input{{font:22px VT323,monospace;background:var(--panel);color:var(--text);border:3px solid var(--line);padding:6px 10px}}
button{{cursor:pointer}}button:hover,button:focus-visible{{border-color:var(--gold)}}input{{flex:1;min-width:0}}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important;transition:none!important}}}}
#hud{{display:flex;justify-content:space-between;gap:8px;flex-wrap:wrap;margin-bottom:4px}}#hearts{{color:var(--red)}}
canvas{{width:100%;image-rendering:pixelated;border:3px solid var(--line);display:block;background:#091015}}
#box{{background:var(--panel);border:3px solid var(--line);padding:10px 12px;margin-top:8px;min-height:150px;position:relative}}
.msg-row{{display:flex;align-items:flex-start;justify-content:space-between;gap:8px}}
#msg{{margin:0 0 6px;flex:1}}#q{{margin:0;color:var(--gold);font-size:26px}}
#banter-btn{{padding:2px 8px;font-size:18px;border-width:2px;flex-shrink:0}}
.row{{display:flex;gap:6px;flex-wrap:wrap;margin-top:8px}}[hidden]{{display:none!important}}
#pad{{display:grid;grid-template-columns:repeat(3,64px);gap:6px;justify-content:center;margin-top:10px}}
#pad button{{touch-action:manipulation}}
#scroll{{background:#f3ecd8;color:#241c17;border:3px solid var(--gold);padding:10px 12px;margin-top:8px}}
#scroll h2{{font:11px 'Press Start 2P',monospace;margin:14px 0 6px;color:#203642}}
#scroll table{{width:100%;border-collapse:collapse;table-layout:fixed;font-size:19px;overflow-wrap:anywhere}}
#scroll th:nth-child(1){{width:31%}}#scroll th:nth-child(2){{width:43%}}#scroll td,#scroll th{{border-bottom:1px solid #b9ad8c;padding:3px 5px;text-align:left;vertical-align:top}}
#scroll.noen td:last-child{{color:transparent;background:#d8cdab}}
#scroll select{{font:20px VT323,monospace}}
#story-box{{background:#ebe0c2;border:2px solid #8a6d3b;padding:10px;margin-top:6px;font-size:21px;line-height:1.45;color:#1f1912}}
#story-box .sw{{display:inline;background:rgba(255,200,87,.35);color:#1f2d38;border:none;border-bottom:2px dotted #6e5225;padding:0 2px;font:inherit;cursor:pointer}}
#story-box .sw:hover,#story-box .sw.active{{background:#ffc857;color:#141a1f}}
#story-peek{{position:fixed;z-index:40;max-width:min(320px,calc(100vw - 20px));background:#17242e;color:#f3ecd8;border:3px solid #ffc857;padding:7px 26px 7px 10px;font-size:19px;line-height:1.25;box-shadow:0 6px 22px rgba(0,0,0,.65)}}
#story-peek .en{{color:var(--cyan);display:block;margin-top:3px}}
#story-peek .pk-tip{{color:#ffc857;display:block;font-size:16px;margin-top:3px}}
#story-peek .pk-x{{position:absolute;top:2px;right:4px;background:transparent;border:none;color:#ffc857;font:18px VT323,monospace;padding:0 4px;cursor:pointer}}
#conj-tip{{margin-top:10px;background:#101c24;border:2px solid var(--gold);padding:8px 10px}}
#conj-tip .tip-head{{display:flex;justify-content:space-between;align-items:center;gap:8px;margin-bottom:6px;color:var(--gold);font-size:20px}}
#conj-tip .tip-head button{{padding:2px 8px;font-size:18px;border-width:2px}}
#conj-tip table{{width:100%;border-collapse:collapse;font-size:19px}}
#conj-tip td{{padding:2px 6px;border-bottom:1px solid #2b4452}}
#conj-tip tr.active{{background:#1f3847;color:var(--cyan)}}
#conj-tip td:first-child{{color:#9bb6c2;width:38%}}
#conj-tip tr.active td:first-child{{color:var(--gold)}}
#tense-tip{{margin-top:10px;background:#101c24;border:2px solid var(--cyan);padding:8px 10px}}
#tense-tip .tip-head{{display:flex;justify-content:space-between;align-items:center;gap:8px;margin-bottom:6px;color:var(--cyan);font-size:20px}}
#tense-tip .tip-head button{{padding:2px 8px;font-size:18px;border-width:2px}}
#tense-tabs{{display:flex;gap:4px;flex-wrap:wrap;margin-bottom:6px}}
#tense-tabs button{{padding:2px 7px;font-size:16px;border-width:2px;color:var(--text)}}
#tense-tabs button.active{{border-color:var(--cyan);color:var(--cyan);background:#1f3847}}
#tense-body{{margin:0;font-size:20px;line-height:1.3}}
#tense-ex{{margin:6px 0 0;color:var(--gold);font-size:19px}}
#scroll .tense-card{{border-bottom:1px solid #b9ad8c;padding:6px 2px;font-size:19px}}
#scroll .tense-card strong{{color:#203642}}
#scroll .tense-card em{{display:block;color:#5a4630;margin-top:2px}}
#restart-m{{display:none;padding:0 6px;font-size:18px;border-width:2px;line-height:1.1}}
#kbd{{display:none}}
button{{-webkit-tap-highlight-color:transparent}}
#c{{touch-action:manipulation}}
@media (max-width:600px){{
  body{{font-size:19px;overflow:hidden}}
  body.reading{{overflow:auto}}
  main{{height:100dvh;display:flex;flex-direction:column;padding:6px;gap:4px;overflow:hidden}}
  body.reading main{{height:auto;min-height:100dvh;overflow:visible}}
  h1{{font-size:11px;margin:2px 0 4px}}
  #hud{{font-size:18px;gap:4px;align-items:center;margin-bottom:0}}
  #restart-m{{display:inline-block}}
  #restart-row{{display:none}}
  canvas{{width:100%;height:auto;max-height:42dvh;object-fit:contain;flex-shrink:0}}
  body.asking canvas{{max-height:29dvh}}
  #box{{margin-top:0;padding:6px 8px;min-height:0;flex:1;display:flex;flex-direction:column;justify-content:flex-start;overflow-y:auto}}
  #msg{{font-size:17px;margin:0 0 2px;line-height:1.18}}
  #q{{font-size:20px;line-height:1.18}}
  .row{{gap:4px;margin-top:4px}}
  button,input{{font-size:18px;padding:4px 7px;border-width:2px}}
  #accents,#go{{display:none}}
  #a{{background:#101c24;border-color:var(--gold);font-size:20px;padding:5px 8px}}
  #moves button{{flex:1;padding:8px 6px}}
  #pad{{grid-template-columns:repeat(3,52px);gap:4px;margin-top:2px;flex-shrink:0;padding-bottom:env(safe-area-inset-bottom,4px)}}
  #pad button{{padding:5px 0;font-size:20px}}
  #kbd{{display:flex;flex-direction:column;gap:4px;flex-shrink:0;padding:2px 0 env(safe-area-inset-bottom,4px);user-select:none;touch-action:manipulation}}
  #kbd .kr{{display:flex;gap:3px;justify-content:center}}
  #kbd button{{flex:1;min-width:0;padding:7px 0;font:21px/1 VT323,monospace;text-align:center;background:#1b2c38;border:2px solid var(--line);color:var(--text);touch-action:manipulation}}
  #kbd button:active{{background:#2d4a5e;border-color:var(--gold);transform:translateY(1px)}}
  #kbd .kr.acc button{{background:#15232d;color:var(--gold);padding:5px 0;font-size:20px}}
  #kbd button.k-del{{flex:1.5;background:#321c26;border-color:#7c4052;color:#ff9aa5}}
  #kbd button.k-sp{{flex:4}}
  #kbd button.k-ok{{flex:1.9;background:#3b3117;border-color:var(--gold);color:var(--gold)}}
  #conj-tip,#tense-tip{{position:fixed;left:10px;right:10px;top:12px;max-height:58dvh;overflow-y:auto;z-index:30;margin-top:0;box-shadow:0 8px 28px rgba(0,0,0,.78)}}
  #scroll{{margin-top:0;padding:8px}}
}}
</style></head><body><main>
<h1>LA MAZMORRA</h1>
<div id="hud"><span id="hearts"></span><span id="where"></span><span><span id="xp"></span> <button id="restart-m" type="button" aria-label="Restart game">↻</button></span></div>
<canvas id="c" width="480" height="320" role="img" aria-label="Dungeon room"></canvas>
<div id="box">
<div class="msg-row"><p id="msg" aria-live="polite"></p><button id="banter-btn" type="button" hidden aria-label="Listen to Spanish line">🔊</button></div>
<p id="q"></p>
<div class="row" id="moves" hidden>
<button id="mA">1 Attack (1 dmg)</button><button id="mL">2 Listen (heal)</button>
</div>
<div id="answer" hidden>
<div class="row"><input id="a" aria-label="Your answer" autocomplete="off" autocapitalize="off" spellcheck="false" enterkeyhint="done" placeholder="Type answer..."><button id="go">OK</button></div>
<div class="row" id="accents"></div>
<div class="row"><button id="lan"></button><button id="tense-btn" type="button" hidden>¿Qué tiempo es?</button><button id="rep" hidden>Replay</button><button id="slow" hidden></button></div>
<div id="conj-tip" hidden>
  <div class="tip-head"><span id="conj-title"></span><button id="conj-close" type="button" aria-label="Close conjugation table">✕</button></div>
  <table id="conj-table"></table>
</div>
<div id="tense-tip" hidden>
  <div class="tip-head"><span>Tiempos verbales</span><button id="tense-close" type="button" aria-label="Close tense guide">✕</button></div>
  <div id="tense-tabs"></div>
  <p id="tense-body"></p>
  <p id="tense-ex"></p>
</div>
</div>
<div class="row" id="next" hidden><button id="nx">Continue</button></div>
</div>
<div id="scroll" hidden>
<div class="row"><label>Log <select id="days"></select></label><button id="hide" aria-pressed="false">Hide English</button></div>
<div id="story-wrap">
  <h2>Historia del día (Gandalf)</h2>
  <div class="row">
    <button id="st-play" type="button">🔊 Escuchar</button>
    <button id="st-stop" type="button">■ Stop</button>
    <span id="st-status" style="font-size:16px;opacity:.78;margin-left:4px;align-self:center"></span>
  </div>
  <div id="story-box"></div>
  <div id="story-peek" hidden></div>
</div>
<div id="tables"></div>
<div class="row"><button id="done">I've studied these</button></div>
</div>
<div id="pad"><span></span><button data-d="0,-1" aria-label="Up">▲</button><span></span><button data-d="-1,0" aria-label="Left">◀</button><button data-d="0,1" aria-label="Down">▼</button><button data-d="1,0" aria-label="Right">▶</button></div>
<div id="kbd" hidden aria-label="On-screen keyboard"></div>
<div class="row" id="restart-row" style="justify-content:center"><button id="restart">Restart game</button></div>
<script>
"use strict";
const $=id=>document.getElementById(id);

const PERSONS=["yo","tú","él / ella","nosotros","vosotros","ellos / ellas"];
const PERSON_PROMPT=["yo","tú","él","nosotros","vosotros","ellos"];
const TENSES=["presente","pretérito indefinido","pretérito imperfecto","pretérito perfecto","futuro simple"];
const TENSE_INFO={{
  "presente":{{
    desc:"El presente expresa acciones habituales, hechos generales o cosas que ocurren ahora mismo. También se usa para planes cercanos.",
    ex:"Ej.: Yo tengo una reunión cada lunes. / Mañana voy al médico."
  }},
  "pretérito indefinido":{{
    desc:"El pretérito indefinido (o pretérito perfecto simple) expresa acciones terminadas en un momento concreto del pasado, sin conexión con el presente.",
    ex:"Ej.: Ayer tuve mucho trabajo y salí tarde de la oficina."
  }},
  "pretérito imperfecto":{{
    desc:"El pretérito imperfecto describe hábitos en el pasado, situaciones continuas o descripciones (cómo era algo o qué estaba pasando).",
    ex:"Ej.: Cuando era niño, iba al parque todos los días."
  }},
  "pretérito perfecto":{{
    desc:"El pretérito perfecto es un tiempo verbal que expresa acciones pasadas vinculadas al presente (hoy, esta semana, alguna vez). Existe en dos formas: compuesto (he hecho) y simple (hice, llamado indefinido).",
    ex:"Ej.: Esta semana he hecho todos los informes."
  }},
  "futuro simple":{{
    desc:"El futuro simple expresa acciones que ocurrirán más adelante, promesas, planes o suposiciones sobre el presente.",
    ex:"Ej.: Mañana tendré la respuesta y te diré todo."
  }}
}};

const CONNECTOR_LOG=[
  ["porque","No salgo porque está lloviendo.","because"],
  ["ya que","Ya que estás aquí, ayúdame con el informe.","since / given that"],
  ["puesto que","Puesto que hay atasco, vamos en metro.","since / seeing that"],
  ["como (al inicio)","Como la línea 5 está cerrada, voy andando.","since / as (at start)"],
  ["sin embargo","Quería ir; sin embargo, no tenía tiempo.","however"],
  ["no obstante","El plan es bueno; no obstante, cuesta mucho.","nevertheless / however"],
  ["sino","No es lunes, sino martes.","but rather (after negation)"],
  ["pero","Es barato, pero no es muy útil.","but"],
  ["aunque","Saldré aunque llueva esta tarde.","although / even though"],
  ["por lo tanto","No hay datos; por lo tanto, no puedo seguir.","therefore"],
  ["así que","Llegamos tarde, así que cogimos un taxi.","so"],
  ["además","Es rápido; además, es muy fácil de usar.","moreover / besides"],
  ["antes de","Lávate las manos antes de comer.","before"],
  ["después de","Hablamos después de la reunión.","after"],
  ["mientras","Leo los correos mientras tomo café.","while"],
  ["con respecto a","Con respecto a tu pregunta, no lo sé.","regarding / with respect to"],
  ["en cuanto a","En cuanto a los plazos, todo va bien.","as for / regarding"],
  ["es decir","Trabaja remoto, es decir, desde casa.","that is to say / i.e."],
  ["por eso","Dormí poco; por eso estoy cansado.","that's why / for that reason"],
  ["en cambio","Él madruga; yo, en cambio, trasnocho.","on the other hand / whereas"]
];

const VERB_TABLE={{
  tener:{{
    "presente":["tengo","tienes","tiene","tenemos","tenéis","tienen"],
    "pretérito indefinido":["tuve","tuviste","tuvo","tuvimos","tuvisteis","tuvieron"],
    "pretérito imperfecto":["tenía","tenías","tenía","teníamos","teníais","tenían"],
    "pretérito perfecto":["he tenido","has tenido","ha tenido","hemos tenido","habéis tenido","han tenido"],
    "futuro simple":["tendré","tendrás","tendrá","tendremos","tendréis","tendrán"]
  }},
  ir:{{
    "presente":["voy","vas","va","vamos","vais","van"],
    "pretérito indefinido":["fui","fuiste","fue","fuimos","fuisteis","fueron"],
    "pretérito imperfecto":["iba","ibas","iba","íbamos","ibais","iban"],
    "pretérito perfecto":["he ido","has ido","ha ido","hemos ido","habéis ido","han ido"],
    "futuro simple":["iré","irás","irá","iremos","iréis","irán"]
  }},
  hacer:{{
    "presente":["hago","haces","hace","hacemos","hacéis","hacen"],
    "pretérito indefinido":["hice","hiciste","hizo","hicimos","hicisteis","hicieron"],
    "pretérito imperfecto":["hacía","hacías","hacía","hacíamos","hacíais","hacían"],
    "pretérito perfecto":["he hecho","has hecho","ha hecho","hemos hecho","habéis hecho","han hecho"],
    "futuro simple":["haré","harás","hará","haremos","haréis","harán"]
  }},
  salir:{{
    "presente":["salgo","sales","sale","salimos","salís","salen"],
    "pretérito indefinido":["salí","saliste","salió","salimos","salisteis","salieron"],
    "pretérito imperfecto":["salía","salías","salía","salíamos","salíais","salían"],
    "pretérito perfecto":["he salido","has salido","ha salido","hemos salido","habéis salido","han salido"],
    "futuro simple":["saldré","saldrás","saldrá","saldremos","saldréis","saldrán"]
  }},
  poder:{{
    "presente":["puedo","puedes","puede","podemos","podéis","pueden"],
    "pretérito indefinido":["pude","pudiste","pudo","pudimos","pudisteis","pudieron"],
    "pretérito imperfecto":["podía","podías","podía","podíamos","podíais","podían"],
    "pretérito perfecto":["he podido","has podido","ha podido","hemos podido","habéis podido","han podido"],
    "futuro simple":["podré","podrás","podrá","podremos","podréis","podrán"]
  }},
  venir:{{
    "presente":["vengo","vienes","viene","venimos","venís","vienen"],
    "pretérito indefinido":["vine","viniste","vino","vinimos","vinisteis","vinieron"],
    "pretérito imperfecto":["venía","venías","venía","veníamos","veníais","venían"],
    "pretérito perfecto":["he venido","has venido","ha venido","hemos venido","habéis venido","han venido"],
    "futuro simple":["vendré","vendrás","vendrá","vendremos","vendréis","vendrán"]
  }},
  poner:{{
    "presente":["pongo","pones","pone","ponemos","ponéis","ponen"],
    "pretérito indefinido":["puse","pusiste","puso","pusimos","pusisteis","pusieron"],
    "pretérito imperfecto":["ponía","ponías","ponía","poníamos","poníais","ponían"],
    "pretérito perfecto":["he puesto","has puesto","ha puesto","hemos puesto","habéis puesto","han puesto"],
    "futuro simple":["pondré","pondrás","pondrá","pondremos","pondréis","pondrán"]
  }},
  conocer:{{
    "presente":["conozco","conoces","conoce","conocemos","conocéis","conocen"],
    "pretérito indefinido":["conocí","conociste","conoció","conocimos","conocisteis","conocieron"],
    "pretérito imperfecto":["conocía","conocías","conocía","conocíamos","conocíais","conocían"],
    "pretérito perfecto":["he conocido","has conocido","ha conocido","hemos conocido","habéis conocido","han conocido"],
    "futuro simple":["conoceré","conocerás","conocerá","conoceremos","conoceréis","conocerán"]
  }},
  pedir:{{
    "presente":["pido","pides","pide","pedimos","pedís","piden"],
    "pretérito indefinido":["pedí","pediste","pidió","pedimos","pedisteis","pidieron"],
    "pretérito imperfecto":["pedía","pedías","pedía","pedíamos","pedíais","pedían"],
    "pretérito perfecto":["he pedido","has pedido","ha pedido","hemos pedido","habéis pedido","han pedido"],
    "futuro simple":["pediré","pedirás","pedirá","pediremos","pediréis","pedirán"]
  }},
  decir:{{
    "presente":["digo","dices","dice","decimos","decís","dicen"],
    "pretérito indefinido":["dije","dijiste","dijo","dijimos","dijisteis","dijeron"],
    "pretérito imperfecto":["decía","decías","decía","decíamos","decíais","decían"],
    "pretérito perfecto":["he dicho","has dicho","ha dicho","hemos dicho","habéis dicho","han dicho"],
    "futuro simple":["diré","dirás","dirá","diremos","diréis","dirán"]
  }},
  ser:{{
    "presente":["soy","eres","es","somos","sois","son"],
    "pretérito indefinido":["fui","fuiste","fue","fuimos","fuisteis","fueron"],
    "pretérito imperfecto":["era","eras","era","éramos","erais","eran"],
    "pretérito perfecto":["he sido","has sido","ha sido","hemos sido","habéis sido","han sido"],
    "futuro simple":["seré","serás","será","seremos","seréis","serán"]
  }},
  estar:{{
    "presente":["estoy","estás","está","estamos","estáis","están"],
    "pretérito indefinido":["estuve","estuviste","estuvo","estuvimos","estuvisteis","estuvieron"],
    "pretérito imperfecto":["estaba","estabas","estaba","estábamos","estabais","estaban"],
    "pretérito perfecto":["he estado","has estado","ha estado","hemos estado","habéis estado","han estado"],
    "futuro simple":["estaré","estarás","estará","estaremos","estaréis","estarán"]
  }},
  ver:{{
    "presente":["veo","ves","ve","vemos","veis","ven"],
    "pretérito indefinido":["vi","viste","vio","vimos","visteis","vieron"],
    "pretérito imperfecto":["veía","veías","veía","veíamos","veíais","veían"],
    "pretérito perfecto":["he visto","has visto","ha visto","hemos visto","habéis visto","han visto"],
    "futuro simple":["veré","verás","verá","veremos","veréis","verán"]
  }},
  volver:{{
    "presente":["vuelvo","vuelves","vuelve","volvemos","volvéis","vuelven"],
    "pretérito indefinido":["volví","volviste","volvió","volvimos","volvisteis","volvieron"],
    "pretérito imperfecto":["volvía","volvías","volvía","volvíamos","volvíais","volvían"],
    "pretérito perfecto":["he vuelto","has vuelto","ha vuelto","hemos vuelto","habéis vuelto","han vuelto"],
    "futuro simple":["volveré","volverás","volverá","volveremos","volveréis","volverán"]
  }},
  escribir:{{
    "presente":["escribo","escribes","escribe","escribimos","escribís","escriben"],
    "pretérito indefinido":["escribí","escribiste","escribió","escribimos","escribisteis","escribieron"],
    "pretérito imperfecto":["escribía","escribías","escribía","escribíamos","escribíais","escribían"],
    "pretérito perfecto":["he escrito","has escrito","ha escrito","hemos escrito","habéis escrito","han escrito"],
    "futuro simple":["escribiré","escribirás","escribirá","escribiremos","escribiréis","escribirán"]
  }}
}};

const V=(inf,pIdx,tense)=>{{
  const ans=VERB_TABLE[inf][tense][pIdx];
  const who=PERSON_PROMPT[pIdx];
  return {{id:inf+"_"+pIdx+"_"+tense,inf,tense,pIdx,q:who+" ___  ("+inf+", "+tense+")",a:[ans],h:"Use the Lantern to view all conjugations"}};
}};
const verbs=[
  V("tener",0,"presente"),V("ir",2,"presente"),V("hacer",3,"presente"),V("salir",0,"presente"),
  V("poder",1,"presente"),V("venir",5,"presente"),V("poner",0,"presente"),V("conocer",0,"presente"),
  V("pedir",2,"presente"),V("decir",0,"presente"),V("ser",3,"presente"),V("estar",1,"presente"),
  V("tener",0,"pretérito indefinido"),V("ir",2,"pretérito indefinido"),V("hacer",2,"pretérito indefinido"),
  V("poder",3,"pretérito indefinido"),V("venir",5,"pretérito indefinido"),V("poner",0,"pretérito indefinido"),
  V("decir",0,"pretérito indefinido"),V("estar",1,"pretérito indefinido"),V("ser",5,"pretérito indefinido"),
  V("pedir",2,"pretérito indefinido"),
  V("ser",0,"pretérito imperfecto"),V("ir",3,"pretérito imperfecto"),V("ver",2,"pretérito imperfecto"),
  V("tener",5,"pretérito imperfecto"),V("hacer",1,"pretérito imperfecto"),V("estar",3,"pretérito imperfecto"),
  V("poner",0,"pretérito perfecto"),V("hacer",1,"pretérito perfecto"),V("volver",2,"pretérito perfecto"),
  V("ver",3,"pretérito perfecto"),V("decir",5,"pretérito perfecto"),V("escribir",0,"pretérito perfecto"),
  V("tener",0,"futuro simple"),V("hacer",3,"futuro simple"),V("salir",1,"futuro simple"),
  V("poder",5,"futuro simple"),V("venir",2,"futuro simple"),V("poner",0,"futuro simple"),
  V("decir",2,"futuro simple"),V("ir",3,"futuro simple")
];

const C=(q,a,h)=>({{id:q,q,a,h}});
const connect=[
  C("No salgo ___ está lloviendo.",["porque","ya que","puesto que"],"because"),
  C("Quería ir; ___, no tenía tiempo.",["sin embargo","no obstante"],"however"),
  C("No es lunes, ___ martes.",["sino"],"but rather"),
  C("___ la línea 5 está cerrada, voy andando.",["como","ya que","puesto que"],"since, at the start"),
  C("Lávate las manos ___ comer.",["antes de"],"before"),
  C("___ a tu pregunta, no lo sé.",["con respecto","en cuanto"],"regarding"),
  C("Saldré a correr ___ llueva esta tarde.",["aunque"],"although / even though"),
  C("No hay datos; ___, no puedo seguir.",["por lo tanto","por eso","así que"],"therefore"),
  C("Llegamos tarde, ___ cogimos un taxi.",["así que","por eso","por lo tanto"],"so"),
  C("Es rápido; ___, es muy fácil de usar.",["además"],"moreover / besides"),
  C("Hablamos ___ la reunión.",["después de","tras"],"after"),
  C("Leo los correos ___ tomo café.",["mientras"],"while"),
  C("Trabaja remoto, ___, desde casa.",["es decir","o sea"],"that is to say"),
  C("Él madruga; yo, ___, trasnocho.",["en cambio","sin embargo"],"on the other hand")
];
const L=(s,en,k)=>({{id:s,s,en,k,q:"Listen, then type the meaning in English."}});
const listen=[
  L("El tren llega con retraso.","The train is arriving late.",[["train"],["late","delay"]]),
  L("He perdido mi billete.","I have lost my ticket.",[["lost"],["ticket"]]),
  L("La salida está a la derecha.","The exit is on the right.",[["exit","way out"],["right"]]),
  L("¿Puedes repetirlo, por favor?","Can you repeat it, please?",[["repeat","say that again","say it again"]]),
  L("Todavía no hemos comido.","We haven't eaten yet.",[["not","n't"],["eaten","had lunch"],["yet","still"]]),
  L("Tenemos que hacer transbordo en Sol.","We have to change trains at Sol.",[["have to","need","must"],["change","transfer","switch"],["sol"]])
];

const DAYS=`{days_js}`.split("\\n").map(l=>{{const [w,d,en]=l.split("|");return{{w,d,en}}}});
const DAY_STORIES={stories_js};
const BANTER={banter_js};
const NUM_DAYS=Math.floor(DAYS.length/20);
const today=()=>new Date().toLocaleDateString("sv");
const dayIdx=()=>Math.max(0,log.length-1);
const dayWords=n=>DAYS.slice((n%NUM_DAYS)*20,(n%NUM_DAYS)*20+20);
const toQuiz=x=>({{id:x.w,q:"What does “"+x.w+"” mean in English?",a:x.en.split("/"),h:x.d}});
const toSpanishQuiz=x=>{{
  const gloss=x.en.split("/").slice(0,2).join(" / ");
  const bareW=x.w.replace(/^(el|la|los|las) /i,"");
  const ans=bareW!==x.w?[x.w,bareW]:[x.w];
  return {{id:"es_"+x.w,q:"How do you say “"+gloss+"” in Spanish?",a:ans,h:x.d+" (starts with “"+x.w.slice(0,Math.min(4,x.w.length))+"…”)"}};
}};
const dailyQuiz=()=>dayWords(dayIdx()).map(toQuiz);
let dailyDeck=[],dailyDeckDay=-1,bossDeck=[];
function shuffle(arr){{
  const a=arr.slice();
  for(let i=a.length-1;i>0;i--){{const j=Math.random()*(i+1)|0;[a[i],a[j]]=[a[j],a[i]]}}
  return a;
}}
function ensureDailyDeck(force=false){{
  const d=dayIdx();
  if(force||dailyDeckDay!==d||dailyDeck.length!==20){{
    dailyDeck=shuffle(dayWords(d));
    dailyDeckDay=d;
  }}
  return dailyDeck;
}}
function freshBossDeck(){{
  bossDeck=shuffle(dayWords(dayIdx())).slice(0,10).map(toSpanishQuiz);
  return bossDeck;
}}
const bossQuiz=()=>bossDeck.length===10?bossDeck:freshBossDeck();
const mixedChunk=(from,to)=>()=>ensureDailyDeck().slice(from,to).map(toQuiz);
const recallQuiz=()=>{{
  const past=[];
  for(let i=0;i<dayIdx();i++)past.push(...dayWords(i));
  return (past.length?past:dayWords(dayIdx())).map(toQuiz);
}};

// 9 rooms: Madrid Metro street -> La entrada (Gandalf) -> 7 dungeons (20 daily words shuffled 7+7+6 across Lizard, Witch, Golem; Boss asks 10 random EN->ES)
const rooms=[
  {{name:"Madrid · Metro",street:true}},
  {{name:"La entrada",npc:true}},
  {{name:"El andén",foe:{{n:"Esqueleto verbal",hp:6,spr:"skeleton",pool:()=>verbs}}}},
  {{name:"El túnel",foe:{{n:"Duende conector",hp:4,spr:"goblin",pool:()=>connect}},chest:true}},
  {{name:"La galería",foe:{{n:"Guerrero lagarto",hp:7,spr:"lizard",pool:mixedChunk(0,7),strictCycle:true}}}},
  {{name:"El sótano",foe:{{n:"La bruja",hp:7,spr:"witch",pool:mixedChunk(7,14),strictCycle:true}}}},
  {{name:"La cámara de piedra",foe:{{n:"Gólem de piedra",hp:6,spr:"golem",pool:mixedChunk(14,20),strictCycle:true}},chest:true}},
  {{name:"La cripta",foe:{{n:"Mago esqueleto",hp:6,spr:"mage",pool:recallQuiz}},chest:true}},
  {{name:"La sala del trono",foe:{{n:"EL REY DE LA MAZMORRA",hp:10,spr:"boss",pool:bossQuiz,strictCycle:true,boss:true}}}}
];

let weak={{}},xp=0,log=[],read="",streak=0,lastDay="",cleared=0;
try{{
  const s=JSON.parse(localStorage.getItem("mazmorra")||"{{}}");
  weak=s.weak||{{}};xp=s.xp||0;log=s.log||[];read=s.read||"";streak=s.streak||0;lastDay=s.lastDay||"";
  if(typeof s.cleared==="number")cleared=s.cleared;
  else{{cleared=lastDay?log.length:0;if(!lastDay&&log.length>1)log=[log[0]]}}
}}catch(e){{}}
const save=()=>{{try{{localStorage.setItem("mazmorra",JSON.stringify({{weak,xp,log,read,streak,lastDay,cleared}}))}}catch(e){{}}}};
const yesterday=()=>new Date(Date.now()-864e5).toLocaleDateString("sv");
const curStreak=()=>(lastDay===today()||lastDay===yesterday())?streak:0;
const bumpStreak=()=>{{
  const td=today();
  if(!log.length)log.push(td);
  cleared=Math.max(cleared,log.length);
  if(lastDay!==td){{
    streak=(lastDay===yesterday())?(streak+1):1;
    lastDay=td;
  }}
  save();
}};
const MADRID_INTRO="Hace un sol increíble en Madrid. Baja por la boca del metro para empezar tu aventura.";
const MAX_HP=4;
let S,mode,hero,foeHp,cur,move,used={{}},roomUsed={{}},onNext,lastEs="",curStoryPlain="",curStoryIdx=0,curAudio=null,activePeekKey="",activePeekStep=0;
let fx={{shake:0,lunge:0,hit:0,fade:1,parts:[],text:[]}};
function fresh(){{S={{room:0,hp:MAX_HP,lan:5,hour:3,shield:1,done:{{}},chest:{{}},notes:{{}}}};roomUsed={{}};ensureDailyDeck(true);enter(0)}}
function setBanterBtn(es){{lastEs=es||"";$("banter-btn").hidden=!lastEs}}
const MALE_ES=/(pablo|jorge|diego|carlos|alvaro|álvaro|raul|raúl|juan|enrique|miguel|mateo|manuel|antonio|alejandro|pedro|sergio|andres|andrés|hombre|male|reed|grandpa|rocko|eddy)/i;
function esVoices(){{
  const y=window.speechSynthesis;if(!y)return[];
  return y.getVoices().filter(v=>v.lang&&v.lang.toLowerCase().startsWith("es"));
}}
function rankVoice(v){{
  let s=0;
  if(v.lang&&v.lang.toLowerCase().startsWith("es-es"))s+=4;
  if(MALE_ES.test(v.name))s+=6;
  if(v.localService)s+=2;
  return s;
}}
function pickVoice(wizard){{
  const list=esVoices();if(!list.length)return null;
  if(wizard)return list.slice().sort((a,b)=>rankVoice(b)-rankVoice(a))[0];
  return list.find(v=>v.lang.toLowerCase().startsWith("es-es"))||list[0];
}}
function setStoryStatus(t){{const el=$("st-status");if(el)el.textContent=t||""}}
function stopAudio(){{
  if(curAudio){{try{{curAudio.onended=null;curAudio.onerror=null;curAudio.pause();curAudio.currentTime=0}}catch(e){{}}curAudio=null}}
  window.speechSynthesis?.cancel();
}}
function storyAudioUrl(idx){{
  return "../audio/stories/gandalf/day_"+String((idx|0)+1).padStart(2,"0")+".mp3";
}}
function playAudioFile(url,fallbackText,rate=0.95,opts={{}}){{
  stopAudio();
  if(!fallbackText)return false;
  const a=new Audio(url);
  a.playbackRate=1.0;
  curAudio=a;
  const fallback=()=>{{
    if(curAudio!==a)return;
    curAudio=null;
    if(opts.status)setStoryStatus("browser voice");
    speakText(fallbackText,rate,opts);
  }};
  if(opts.status)a.onplaying=()=>{{if(curAudio===a)setStoryStatus("🎙 Gandalf")}};
  a.onended=()=>{{if(curAudio===a)curAudio=null}};
  a.onerror=fallback;
  const p=a.play();
  if(p&&typeof p.catch==="function")p.catch(fallback);
  return true;
}}
function playStoryAudio(rate=0.78){{
  return playAudioFile(storyAudioUrl(curStoryIdx),curStoryPlain,rate,{{pitch:0.5,wizard:true,status:true}});
}}
function speakText(txt,rate=0.95,opts={{}}){{
  stopAudio();
  const y=window.speechSynthesis;if(!y||!txt)return false;
  const u=new SpeechSynthesisUtterance(txt);
  u.lang="es-ES";u.rate=rate;u.pitch=opts.pitch??1;
  const v=pickVoice(!!opts.wizard);
  if(v){{u.voice=v;u.lang=v.lang}}
  y.speak(u);return true;
}}
window.speechSynthesis?.getVoices?.();
function enter(n){{
  S.room=n;const r=rooms[n];
  hero={{x:2,y:r.street?7:5,dx:0,dy:0,t:0}};fx.fade=1;fx.parts=[];mode="walk";
  setBanterBtn(r.street?MADRID_INTRO:"");
  say(r.street?"«"+MADRID_INTRO+"» (Walk right into the Metro stairs!)":r.npc?(read===today()?"Today's words are done. The door is open. Talk to Gandalf to reread the story & log.":"Gandalf is waiting down in the station. Walk up to him for today's story & words."):S.done[n]?"The room is quiet. Go east.":r.foe.boss?"El Rey de la Mazmorra blocks the way. Walk up to him (or inspect the note at top-left).":"Walk up to the monster — or read the glowing note on the floor first!");
  hideConj();hideTense();ui();hud();
}}
function say(m,q=""){{$("msg").textContent=m;$("q").textContent=q}}
const isMobileKbd=()=>(window.innerWidth||1000)<=600;
function syncInputMode(){{
  const m=isMobileKbd(),a=$("a");
  if(!a)return;
  a.readOnly=m;
  a.setAttribute("inputmode",m?"none":"text");
}}
function ui(){{
  $("moves").hidden=mode!=="move";
  $("answer").hidden=mode!=="ask";
  $("kbd").hidden=mode!=="ask";
  $("next").hidden=mode!=="next";
  $("pad").hidden=mode!=="walk";
  $("scroll").hidden=mode!=="read";
  $("box").hidden=mode==="read";
  document.body?.classList?.toggle("reading",mode==="read");
  document.body?.classList?.toggle("asking",mode==="ask");
}}
function hud(){{
  $("hearts").textContent="♥".repeat(Math.floor(S.hp))+(S.hp%1?"½":"")+(S.shield?" 🛡":"");
  $("where").textContent=(S.room+1)+"/"+rooms.length+" · "+rooms[S.room].name;
  $("xp").textContent="🔥 "+curStreak()+" · XP "+xp;
}}
function pause(m,fn,es=""){{hideConj();hideTense();mode="next";say(m);setBanterBtn(es);onNext=fn;ui();$("nx").focus()}}
let fightSolved={{}},fightAsked={{}},lastAskedId="";
function pick(pool,key="global",strict=false){{
  const inCombat=move==="A"&&key!=="chest";
  let avail=inCombat?pool.filter(i=>!fightSolved[i.id]):pool.slice();
  if(!avail.length)avail=pool.slice();
  let l;
  if(inCombat){{
    l=avail.filter(i=>!fightAsked[i.id]);
    if(!l.length){{avail.forEach(i=>delete fightAsked[i.id]);l=avail}}
    if(l.length>1&&lastAskedId)l=l.filter(i=>i.id!==lastAskedId);
  }}else{{
    const bagUsed=strict?(roomUsed[S.room]=roomUsed[S.room]||{{}}):used;
    l=avail.filter(i=>!bagUsed[i.id]);
    if(!l.length){{avail.forEach(i=>delete bagUsed[i.id]);l=avail}}
    if(l.length>1&&lastAskedId)l=l.filter(i=>i.id!==lastAskedId);
  }}
  let i;
  if(strict||inCombat){{
    if(strict){{i=l[Math.random()*l.length|0]}}
    else{{
      const bag=[];
      l.forEach(x=>{{for(let k=0;k<1+2*(weak[x.id]||0);k++)bag.push(x)}});
      i=bag[Math.random()*bag.length|0];
    }}
  }}else{{
    const bag=[];
    l.forEach(x=>{{for(let k=0;k<1+2*(weak[x.id]||0);k++)bag.push(x)}});
    i=bag[Math.random()*bag.length|0];
  }}
  if(inCombat)fightAsked[i.id]=1;
  else{{const bagUsed=strict?(roomUsed[S.room]=roomUsed[S.room]||{{}}):used;bagUsed[i.id]=1}}
  lastAskedId=i.id;
  return i;
}}
function speak(rate){{return speakText(cur&&cur.s,rate)}}
function hideConj(){{$("conj-tip").hidden=true}}
function showConj(item){{
  const forms=VERB_TABLE[item.inf][item.tense];
  $("conj-title").textContent=item.inf+" · "+item.tense;
  const tb=$("conj-table");tb.textContent="";
  PERSONS.forEach((p,idx)=>{{
    const tr=tb.insertRow();
    if(idx===item.pIdx)tr.className="active";
    const td1=tr.insertCell();td1.textContent=p;
    const td2=tr.insertCell();td2.textContent=forms[idx];
  }});
  $("conj-tip").hidden=false;
}}
function hideTense(){{$("tense-tip").hidden=true}}
function showTense(tense){{
  const info=TENSE_INFO[tense]||TENSE_INFO["presente"];
  const tabs=$("tense-tabs");tabs.textContent="";
  TENSES.forEach(t=>{{
    const b=document.createElement("button");b.type="button";
    b.textContent=t.replace("pretérito ","pret. ");
    if(t===tense)b.className="active";
    b.onclick=()=>showTense(t);
    tabs.append(b);
  }});
  $("tense-body").textContent=info.desc;
  $("tense-ex").textContent=info.ex;
  $("tense-tip").hidden=false;
}}
function ask(item,m){{
  cur=item;mode="ask";hideConj();hideTense();setBanterBtn("");say(m,item.q);ui();
  const isL=!!item.s,isV=!!item.inf;
  $("rep").hidden=$("slow").hidden=!isL;
  $("tense-btn").hidden=!isV;
  $("lan").textContent=(isV?"Lantern · Conjugations (":"Lantern (")+S.lan+")";
  $("slow").textContent="Hourglass ("+S.hour+")";
  if(isL&&!speak(.95))say("No voice on this device, so read it:",item.s);
  $("a").value="";
  if(!isMobileKbd())$("a").focus({{preventScroll:true}});
}}
function startFight(){{
  const f=rooms[S.room].foe,b=BANTER[S.room]||{{}};
  foeHp=f.hp;move="";mode="move";fightSolved={{}};fightAsked={{}};lastAskedId="";
  if(f.boss)freshBossDeck();
  say(f.n+": «"+(b.intro||"¡En guardia!")+"» — Choose your move.");
  setBanterBtn(b.intro||"");
  ui();
}}
function choose(m){{
  move=m;const f=rooms[S.room].foe;
  const item=m==="L"?pick(listen,"listen",false):pick(f.pool(),S.room,!!f.strictCycle);
  ask(item,m==="A"?"Attack!":"You stop and listen.");
}}
const norm=s=>s.toLowerCase().normalize("NFC").replace(/[¿?¡!.,;:"“”()]/g,"").replace(/’/g,"'").replace(/-/g," ").replace(/\\s+/g," ").trim();
const bare=s=>s.normalize("NFD").replace(/[\\u0300-\\u036f]/g,"");
const EN_SYN=[
  [/\\b(waking up|wake up|awaken|rising|rise)\\b/g,"get up"],
  [/\\b(refrigerator|icebox)\\b/g,"fridge"],
  [/\\b(due date|time limit|cutoff)\\b/g,"deadline"],
  [/\\b(error|defect|glitch|mistake|fault|bug)\\b/g,"failure"],
  [/\\b(neighbour)\\b/g,"neighbor"],[/\\b(realise)\\b/g,"realize"],[/\\b(cosy)\\b/g,"cozy"],[/\\b(kerb)\\b/g,"curb"],
  [/\\b(gridlock|congestion|traffic jam|traffic)\\b/g,"traffic jam"],
  [/\\b(be in the mood for|in the mood for|feel like|crave|want to|want)\\b/g,"fancy"],
  [/\\b(be fed up with|be fed up|fed up with|be sick of|sick of it|sick of|tired of|had enough of)\\b/g,"fed up"],
  [/\\b(sidewalk|footpath|walkway)\\b/g,"pavement"],
  [/\\b(faucet)\\b/g,"tap"],[/\\b(outlet|power outlet|wall socket)\\b/g,"socket"],
  [/\\b(power outage|power failure|power cut|outage)\\b/g,"blackout"],
  [/\\b(remote control|controller|tv remote)\\b/g,"remote"],
  [/\\b(coin purse|wallet)\\b/g,"purse"],
  [/\\b(frying pan|skillet)\\b/g,"pan"],
  [/\\b(tremble|shake with cold|shake)\\b/g,"shiver"],
  [/\\b(rumor|rumour)\\b/g,"gossip"],
  [/\\b(great deal|good deal|deal|haggle)\\b/g,"bargain"],
  [/\\b(revert|undo|go back|reverse)\\b/g,"rollback"],
  [/\\b(estimate|quote)\\b/g,"budget"],
  [/\\b(collect|compile|assemble)\\b/g,"gather"],
  [/\\b(put off|delay|reschedule)\\b/g,"postpone"],
  [/\\b(be wiped out|wiped out|be exhausted|be worn out|worn out|knackered|dead tired)\\b/g,"exhausted"],
  [/\\b(lazy)\\b/g,"laziness"],
  [/\\b(muscle soreness|muscle pain|sore muscles|sore|stiffness)\\b/g,"soreness"],
  [/\\b(switch off|shut off|power off)\\b/g,"turn off"],
  [/\\b(split up|itemize|itemise)\\b/g,"break down"],
  [/\\b(handoff|takeover|relief)\\b/g,"handover"],
  [/\\b(wrap up|finish off|complete)\\b/g,"finish off"],
  [/\\b(get up to date|get up to speed)\\b/g,"catch up"],
  [/\\b(get done|push through|move forward)\\b/g,"pull off"],
  [/\\b(kick off|start up|set in motion)\\b/g,"launch"],
  [/\\b(rethink|reconsider|sleep on)\\b/g,"think over"],
  [/\\b(give the green light|green light|sign off|give the ok)\\b/g,"approve"],
  [/\\b(be stuck|stall)\\b/g,"get stuck"],
  [/\\b(be waiting on|be waiting for|waiting for|keep an eye on|stay on top of)\\b/g,"waiting on"],
  [/\\b(make the most of|seize)\\b/g,"take advantage of"],
  [/\\b(learn about|hear about)\\b/g,"find out"],
  [/\\b(cope|figure it out|make do)\\b/g,"manage"],
  [/\\b(look forward to|be eager to)\\b/g,"feel like"],
  [/\\b(store|shop)\\b/g,"shop"],[/\\b(apartment|flat)\\b/g,"house"],[/\\b(cushion)\\b/g,"pillow"]
];
const EN_STOP=new Set(["the","a","an","to","be","of","in","on","for","very","really","something","someone","sth","sb","it","my","your","ones"]);
function canonEn(s){{
  let x=norm(s).replace(/^(to be|to|be|a|an|the) /,"");
  for(const [re,rep] of EN_SYN)x=x.replace(re,rep);
  return x.replace(/\\s+/g," ").trim();
}}
function enTokens(s){{return canonEn(s).split(" ").filter(w=>w&&!EN_STOP.has(w))}}
function lev1(a,b){{
  if(a===b)return true;
  if(Math.min(a.length,b.length)<5||Math.abs(a.length-b.length)>1)return false;
  let i=0,j=0,diff=0;
  while(i<a.length&&j<b.length){{
    if(a[i]===b[j]){{i++;j++}}
    else{{if(++diff>1)return false;if(a.length>b.length)i++;else if(b.length>a.length)j++;else{{i++;j++}}}}
  }}
  return diff+(a.length-i)+(b.length-j)<=1;
}}
function matchEn(v,list){{
  const cv=canonEn(v),vt=enTokens(v);
  for(const raw of list){{
    const cr=canonEn(raw);
    if(cv===cr||lev1(cv,cr))return true;
    const rt=enTokens(raw);
    if(rt.length&&vt.length&&rt.every(w=>vt.some(u=>u===w||lev1(u,w)))&&vt.length<=rt.length+2)return true;
  }}
  return false;
}}
function check(v){{
  if(cur.s)return{{ok:cur.k.every(g=>g.some(w=>w==="n't"?v.includes(w):(" "+v+" ").includes(" "+w)))}};
  const list=cur.a,isWord=cur.q.startsWith("What does");
  const t=isWord?v.replace(/^(the|a|an|to) /,""):v;
  if(list.includes(t))return{{ok:true}};
  if(isWord&&matchEn(v,list))return{{ok:true,syn:true}};
  if(S.shield&&list.some(x=>bare(x)===bare(t))){{S.shield=0;return{{ok:true,sh:true}}}}
  return{{ok:false}};
}}
function submit(){{
  if(mode!=="ask")return;
  const v=norm($("a").value);if(!v){{$("msg").textContent="Type an answer first.";return}}
  const r=check(v),right=cur.s?"“"+cur.s+"” = "+cur.en:cur.a[0];
  if(r.ok){{if(weak[cur.id])weak[cur.id]--;xp+=10;if(move==="A")fightSolved[cur.id]=1}}else weak[cur.id]=(weak[cur.id]||0)+1;
  const extra=r.sh?" Shield used, mind the accent: "+right:r.syn?" (card: "+right+")":cur.s?" "+right:"";
  if(move==="chest"){{
    save();if(r.ok){{S.lan++;S.hp=Math.min(MAX_HP,S.hp+1)}}hud();
    return pause(r.ok?"The chest opens! +1 lantern, +1 heart."+extra:"The chest stays shut. It means: "+right,()=>{{mode="walk";setBanterBtn("");say("Go east.");ui()}});
  }}
  const f=rooms[S.room].foe,b=BANTER[S.room]||{{}};
  let m,line="";
  if(r.ok){{
    if(move==="L"){{S.hp=Math.min(MAX_HP,S.hp+1);burst(48,96,"#7ee081");m="Well heard! You recover a heart."}}
    else{{foeHp-=1;fx.lunge=20;fx.hit=24;burst(176,80,"#ffc857");float("-1",176,60,"#ffc857");line=foeHp>0?(b.hit||""):(b.defeat||"");m="Hit!"+(line?" «"+line+"»":"")}}
    m+=extra;
  }}else{{
    S.hp-=0.5;fx.shake=20;float("-½",48,70,"#ff5d6c");m="Ouch! Answer: "+right;
  }}
  save();hud();
  if(S.hp<=0)return pause(m+" You fainted. Missed items will come back more often.",fresh);
  if(foeHp<=0){{
    S.done[S.room]=1;xp+=f.boss?120:30;if(f.boss)bumpStreak();save();hud();burst(176,80,"#f3ecd8");
    return pause(m+" "+f.n+" is defeated!",()=>{{
      if(f.boss)return pause("¡Victoria! You conquered La Mazmorra with "+xp+" XP. 🔥 "+curStreak()+"-day streak! Come back tomorrow for new words!",fresh);
      mode="walk";setBanterBtn("");say(rooms[S.room].chest?"A chest! Walk to it, or head east.":"The door opens. Go east.");ui();
    }},b.defeat||"");
  }}
  pause(m,()=>{{mode="move";setBanterBtn("");say("Your turn. Choose your move.");ui()}},line);
}}

function renderStory(n){{
  curStoryIdx=n%NUM_DAYS;
  setStoryStatus("");
  const raw=DAY_STORIES[curStoryIdx]||"";
  const words=dayWords(n);
  const byW={{}};
  words.forEach(x=>byW[x.w]=x);
  const box=$("story-box");box.textContent="";
  const peek=$("story-peek");peek.hidden=true;peek.textContent="";
  activePeekKey="";activePeekStep=0;
  let plain="";
  const parts=raw.split(/(\\[\\[[^\\]]+\\]\\])/g);
  parts.forEach(part=>{{
    const m=part.match(/^\\[\\[([^|\\]]+)\\|([^\\]]+)\\]\\]$/);
    if(!m){{box.append(part);plain+=part;return}}
    const key=m[1],disp=m[2],info=byW[key];
    plain+=disp;
    const btn=document.createElement("button");
    btn.type="button";btn.className="sw";btn.textContent=disp;
    btn.onclick=ev=>{{
      ev.stopPropagation();
      box.querySelectorAll(".sw.active").forEach(b=>b.classList.remove("active"));
      btn.classList.add("active");
      if(activePeekKey===key){{activePeekStep=Math.min(2,activePeekStep+1)}}
      else{{activePeekKey=key;activePeekStep=1}}
      peek.textContent="";
      const xBtn=document.createElement("button");
      xBtn.type="button";xBtn.className="pk-x";xBtn.textContent="✕";
      xBtn.setAttribute("aria-label","Close definition");
      xBtn.onclick=e=>{{e.stopPropagation();peek.hidden=true;btn.classList.remove("active");activePeekKey="";activePeekStep=0}};
      const st=document.createElement("strong");st.style.color="#ffc857";st.textContent=key+": ";
      const sp=document.createElement("span");sp.textContent=info?info.d:"";
      peek.append(xBtn,st,sp);
      if(activePeekStep>=2&&info){{
        const en=document.createElement("span");en.className="en";en.textContent="EN: "+info.en.split("/").join(", ");
        peek.append(en);
      }}else{{
        const tip=document.createElement("span");tip.className="pk-tip";tip.textContent="[tap word again for English]";
        peek.append(tip);
      }}
      peek.hidden=false;
      // Anchor bubble cleanly above or below the tapped word, clamped inside viewport
      const br=btn.getBoundingClientRect();
      const vw=window.innerWidth||390,vh=window.innerHeight||700;
      const pw=Math.min(320,vw-20);
      const left=Math.max(10,Math.min(br.left+br.width/2-pw/2,vw-pw-10));
      peek.style.left=Math.round(left)+"px";
      peek.style.width=Math.round(pw)+"px";
      const ph=peek.offsetHeight||84;
      const below=br.bottom+6;
      const top=(below+ph<vh-10)?below:Math.max(10,br.top-ph-6);
      peek.style.top=Math.round(top)+"px";
    }};
    box.append(btn);
  }});
  curStoryPlain=plain;
}}
document.addEventListener("click",e=>{{
  const p=$("story-peek");
  if(p&&!p.hidden&&!p.contains(e.target)&&!e.target.classList?.contains("sw")){{
    p.hidden=true;activePeekKey="";activePeekStep=0;
    $("story-box")?.querySelectorAll(".sw.active").forEach(b=>b.classList.remove("active"));
  }}
}});

function showDay(n){{
  renderStory(n);
  const l=dayWords(n),t=$("tables");t.textContent="";
  [["Trabajo",0],["General",10]].forEach(([name,from])=>{{
    const h=document.createElement("h2");h.textContent=name;
    const tb=document.createElement("table");
    [["Palabra","Definición","English"]].concat(l.slice(from,from+10).map(x=>[x.w,x.d,x.en.split("/").join(", ")])).forEach((r,i)=>{{
      const tr=tb.insertRow();r.forEach(c=>{{const e=document.createElement(i?"td":"th");e.textContent=c;tr.append(e)}})
    }});
    t.append(h,tb);
  }});
  const cd=document.createElement("details");cd.className="log-fold";
  const cs=document.createElement("summary");cs.textContent="Conectores ("+CONNECTOR_LOG.length+")";
  const ctb=document.createElement("table");
  [["Conector","Ejemplo","English"]].concat(CONNECTOR_LOG).forEach((r,i)=>{{
    const tr=ctb.insertRow();r.forEach(c=>{{const e=document.createElement(i?"td":"th");e.textContent=c;tr.append(e)}})
  }});
  cd.append(cs,ctb);t.append(cd);
  const td=document.createElement("details");td.className="log-fold";
  const ts=document.createElement("summary");ts.textContent="Tiempos verbales";
  td.append(ts);
  TENSES.forEach(tn=>{{
    const div=document.createElement("div");div.className="tense-card";
    const st=document.createElement("strong");st.textContent=tn+": ";
    const sp=document.createElement("span");sp.textContent=TENSE_INFO[tn].desc;
    const em=document.createElement("em");em.textContent=TENSE_INFO[tn].ex;
    div.append(st,sp,em);td.append(div);
  }});
  t.append(td);
}}
function openLog(){{
  const td=today();
  if(!log.length){{log.push(td);ensureDailyDeck(true);save()}}
  else if(cleared>=log.length&&lastDay!==td&&log[log.length-1]!==td){{log.push(td);ensureDailyDeck(true);save()}}
  const sel=$("days");sel.textContent="";
  log.forEach((d,i)=>sel.add(new Option("Day "+(i+1)+" · "+d,i)));
  sel.value=log.length-1;showDay(log.length-1);mode="read";ui();
}}
$("days").onchange=e=>showDay(+e.target.value);
$("hide").onclick=()=>{{const on=$("scroll").classList.toggle("noen");$("hide").setAttribute("aria-pressed",on);$("hide").textContent=on?"Show English":"Hide English"}};
$("st-play").onclick=()=>playStoryAudio(0.78);
$("st-stop").onclick=()=>stopAudio();
$("done").onclick=()=>{{stopAudio();read=today();save();mode="walk";say("«Good. Remember all 20 words: you'll face every one of them in the dungeon.» The door east is open.");ui()}};

function step(dx,dy){{
  if(mode!=="walk"||hero.t>0)return;
  const x=hero.x+dx,y=hero.y+dy,r=rooms[S.room];
  if(r.street){{
    if(x<1||x>13||y<6||y>8)return;
    if(x>=9&&y>=6&&y<=8)return enter(1);
    if(dx)hero.left=dx<0;hero.dx=dx;hero.dy=dy;hero.x=x;hero.y=y;hero.t=8;
    return;
  }}
  const open=r.npc?read===today():S.done[S.room];
  if(x===14&&y===5&&open&&S.room<rooms.length-1)return enter(S.room+1);
  if(x<1||x>13||y<1||y>8)return;
  if(r.npc&&x===7&&y===4)return openLog();
  if(BANTER[S.room]&&x===4&&y===2){{
    const b=BANTER[S.room];
    let bonusMsg="";
    if(b.bonus&&!S.notes[S.room]){{
      S.notes[S.room]=1;
      if(b.bonus==="lan"){{S.lan++;bonusMsg=" (+1 Lantern!)"}}
      else if(b.bonus==="hour"){{S.hour++;bonusMsg=" (+1 Hourglass!)"}}
      hud();
    }}
    say(b.note+bonusMsg);
    setBanterBtn(b.note.replace(/.*«|»/g,""));
    return;
  }}
  if(r.foe&&!S.done[S.room]&&x>=10&&y>=4&&y<=6)return startFight();
  if(r.chest&&S.done[S.room]&&!S.chest[S.room]&&x===7&&y===2){{S.chest[S.room]=1;move="chest";return ask(pick(dailyQuiz()),"A word is carved on the lock.")}}
  if(dx)hero.left=dx<0;hero.dx=dx;hero.dy=dy;hero.x=x;hero.y=y;hero.t=8;
}}

const ctx=$("c").getContext("2d");
const IMG={{}};
for(const[k,v]of Object.entries({sprites_js})){{const i=new Image();i.src=v;IMG[k]=i}}
const BG={{}};
for(const[k,v]of Object.entries({bgs_js})){{const i=new Image();i.src=v;BG[k]=i}}
const MON_H={{skeleton:78,goblin:68,golem:86,lizard:76,witch:78,mage:80,boss:92}};
function mon(k,cx,by,h){{
  const i=IMG[k];if(!i||!i.complete||!i.naturalWidth)return;
  const w=h*i.naturalWidth/i.naturalHeight;
  ctx.imageSmoothingEnabled=false;
  ctx.drawImage(i,Math.round(cx-w/2),Math.round(by-h),Math.round(w),Math.round(h));
}}
const P={{k:"#1a1423",o:"#ff8c42",y:"#ffc857",w:"#f3ecd8",b:"#8a5a2b"}};
const SP={{
  chest:["............",".oooooooooo.","oyooooooooyo","oyooooooooyo","kkkkkyykkkkk","oyoooyyoooyo","oyooooooooyo","oooooooooooo"],
  note:["..kkkkkkkk..",".kwwwwwwwwk.",".kwbbwbbwwk.",".kwwwwwwwwk.",".kwbbbbwwwk.",".kwwwwwwwwk.",".kwbbwwbwk..","..kkkkkkkk.."]
}};
function spr(n,x,y,s=1){{SP[n].forEach((row,j)=>[...row].forEach((c,i)=>{{if(P[c]){{ctx.fillStyle=P[c];ctx.fillRect(Math.round(x+i*s),Math.round(y+j*s),s,s)}}}}))}}
const R=(x,y,w,h,c)=>{{ctx.fillStyle=c;ctx.fillRect(x,y,w,h)}};
function burst(x,y,c){{for(let i=0;i<18;i++)fx.parts.push({{x,y,vx:Math.random()*4-2,vy:Math.random()*4-3,l:30,c}})}}
function float(t,x,y,c){{fx.text.push({{t,x,y,c,l:45}})}}
const still=matchMedia("(prefers-reduced-motion:reduce)").matches;
let tick=0;
function drawBg(key){{
  const b=BG[key];
  ctx.setTransform(1,0,0,1,0,0);
  if(b&&b.complete&&b.naturalWidth){{ctx.imageSmoothingEnabled=false;ctx.drawImage(b,0,0,480,320)}}
  else{{ctx.fillStyle="#101c24";ctx.fillRect(0,0,480,320)}}
  ctx.setTransform(2,0,0,2,0,0);
}}
function draw(){{
  tick++;const t=still?0:tick,bob=Math.sin(t/18)*2|0,r=rooms[S.room];
  const fight=(mode!=="walk"&&r.foe&&move!=="chest"&&(!S.done[S.room]||fx.hit>0||mode==="next"));
  ctx.setTransform(2,0,0,2,0,0);ctx.save();if(fx.shake>0&&!still)ctx.translate((fx.shake%4<2?-3:3),0);
  if(fight){{
    drawBg(r.foe.boss?"boss":"combat");
    // Subtle warm firelight pulse
    const pulse=0.04+Math.sin(t/11)*0.025;
    ctx.fillStyle="rgba(255,160,60,"+pulse.toFixed(3)+")";ctx.fillRect(0,0,240,160);
    // Soft ground contact shadows
    ctx.fillStyle="rgba(0,0,0,0.45)";
    ctx.fillRect(30,130,36,5);ctx.fillRect(160,130,44,5);
    const l=fx.lunge>0?Math.sin(fx.lunge/20*Math.PI)*70:0;
    mon("hero",48+l,133+(bob>0?1:0),74);
    if(foeHp>0&&!(fx.hit>0&&fx.hit%6<3)){{
      const rush=fx.shake>0&&!still?Math.sin(fx.shake/20*Math.PI)*55:0;
      mon(r.foe.spr,182-rush+(fx.hit>0?4:0),133+bob,MON_H[r.foe.spr]||76);
    }}
    R(146,12,86,10,"rgba(12,20,26,0.85)");
    R(148,14,82,6,"#23333d");R(148,14,Math.max(0,82*foeHp/r.foe.hp),6,"#ff5d6c");
    ctx.fillStyle="#f3ecd8";ctx.font="12px VT323,monospace";ctx.textAlign="right";
    ctx.fillText(r.foe.n+" ("+foeHp+"/"+r.foe.hp+")",232,10);
  }}else if(r.street){{
    drawBg("madrid");
    // Pulsing arrow pointing straight down into the Metro stairs
    const bobA=Math.sin(t/9)*2|0;
    ctx.fillStyle="rgba(20,32,42,0.8)";ctx.fillRect(142,102+bobA,16,12);
    ctx.fillStyle="#ffc857";ctx.font="14px VT323,monospace";ctx.textAlign="center";ctx.fillText("▼",150,112+bobA);
    if(hero.t>0)hero.t--;
    const k=hero.t*2,hx=hero.x*16+8-hero.dx*k,hb=hero.y*16+19-hero.dy*k-(hero.t%4>1?1:0);
    ctx.fillStyle="rgba(0,0,0,0.35)";ctx.fillRect(hx-10,hb-2,20,4);
    ctx.save();if(hero.left){{ctx.translate(hx*2,0);ctx.scale(-1,1)}}mon("hero",hx,hb,36);ctx.restore();
  }}else{{
    drawBg("walk");
    const pulse=0.03+Math.sin(t/13)*0.02;
    ctx.fillStyle="rgba(255,170,70,"+pulse.toFixed(3)+")";ctx.fillRect(0,0,240,160);
    // East door lock/open marker on arched doorway
    const open=r.npc?read===today():S.done[S.room];
    if(S.room<rooms.length-1){{
      if(open){{
        const glow=0.35+Math.sin(t/10)*0.2;
        ctx.fillStyle="rgba(126,224,129,"+glow.toFixed(2)+")";ctx.fillRect(216,74,10,16);
        ctx.fillStyle="#7ee081";ctx.font="12px VT323,monospace";ctx.textAlign="right";ctx.fillText("▶",236,86);
      }}else{{
        R(218,80,8,8,"#8a5a2b");R(220,82,4,4,"#ffc857");
      }}
    }}
    // Interactive glowing room note scroll at (4,2)
    if(BANTER[S.room]){{
      const ng=0.25+Math.sin(t/12)*0.15;
      ctx.fillStyle="rgba(255,200,87,"+ng.toFixed(2)+")";ctx.fillRect(64,33,14,12);
      spr("note",65,34,1);
    }}
    if(r.npc){{
      ctx.fillStyle="rgba(0,0,0,0.4)";ctx.fillRect(108,82,24,4);
      mon("guard",120,84+(bob>0?1:0),38);
      ctx.fillStyle="#ffc857";ctx.font="12px VT323,monospace";ctx.textAlign="center";ctx.fillText("Gandalf",120,42);
    }}
    if(r.foe&&!S.done[S.room]){{
      ctx.fillStyle="rgba(0,0,0,0.4)";ctx.fillRect(174,101,28,4);
      mon(r.foe.spr,188,104+bob,r.foe.boss?54:42);
    }}
    if(r.chest&&S.done[S.room]){{spr("chest",114,34,1);if(S.chest[S.room])R(116,35,8,2,"#000")}}
    if(hero.t>0)hero.t--;
    const k=hero.t*2,hx=hero.x*16+8-hero.dx*k,hb=hero.y*16+15-hero.dy*k-(hero.t%4>1?1:0);
    ctx.fillStyle="rgba(0,0,0,0.4)";ctx.fillRect(hx-10,hb-2,20,4);
    ctx.save();if(hero.left){{ctx.translate(hx*2,0);ctx.scale(-1,1)}}mon("hero",hx,hb,34);ctx.restore();
  }}
  fx.parts=fx.parts.filter(p=>p.l-->0);fx.parts.forEach(p=>{{p.x+=p.vx;p.y+=p.vy;p.vy+=.15;R(p.x|0,p.y|0,3,3,p.c)}});
  fx.text=fx.text.filter(p=>p.l-->0);ctx.font="20px VT323,monospace";ctx.textAlign="center";
  fx.text.forEach(p=>{{p.y-=.5;ctx.fillStyle=p.c;ctx.fillText(p.t,p.x,p.y)}});
  ctx.restore();
  if(fx.fade>0){{ctx.fillStyle="rgba(0,0,0,"+fx.fade+")";ctx.fillRect(0,0,240,160);fx.fade-=.05}}
  for(const k of["shake","lunge","hit"])if(fx[k]>0)fx[k]--;
  requestAnimationFrame(draw);
}}

for(const ch of"áéíóúüñ"){{
  const b=document.createElement("button");b.textContent=ch;
  b.onclick=()=>{{const a=$("a");a.setRangeText(ch,a.selectionStart,a.selectionEnd,"end");a.focus()}};
  $("accents").append(b);
}}
const KBD_ROWS=[
  ["á","é","í","ó","ú","ü","ñ"],
  ["q","w","e","r","t","y","u","i","o","p"],
  ["a","s","d","f","g","h","j","k","l"],
  ["z","x","c","v","b","n","m","⌫"],
  ["'"," ","OK ↵"]
];
function pressKey(k){{
  const a=$("a");
  if(k==="⌫"){{a.value=a.value.slice(0,-1);return}}
  if(k==="OK ↵"){{submit();return}}
  a.value+=k;
}}
KBD_ROWS.forEach((row,idx)=>{{
  const d=document.createElement("div");
  d.className=idx===0?"kr acc":"kr";
  row.forEach(k=>{{
    const b=document.createElement("button");
    b.type="button";
    b.textContent=k===" "?"SPACE":k;
    if(k==="⌫")b.className="k-del";
    else if(k===" ")b.className="k-sp";
    else if(k==="OK ↵")b.className="k-ok";
    const fire=e=>{{e.preventDefault();pressKey(k)}};
    b.onpointerdown=fire;
    b.onclick=e=>{{if(e.detail===0)fire(e)}};
    d.append(b);
  }});
  $("kbd").append(d);
}});
syncInputMode();
addEventListener("resize",syncInputMode);
let armed;
const disarm=()=>{{clearTimeout(armed);armed=0;$("restart").textContent="Restart game";$("restart-m").textContent="↻"}};
const doRestart=()=>{{
  if(!armed){{$("restart").textContent="Tap again to restart";$("restart-m").textContent="↻?";armed=setTimeout(disarm,3000);return}}
  disarm();stopAudio();used={{}};roomUsed={{}};move="";fx.shake=fx.lunge=fx.hit=0;fx.text=[];hideConj();hideTense();$("scroll").hidden=true;fresh();
}};
$("restart").onclick=doRestart;
$("restart-m").onclick=doRestart;
$("go").onclick=submit;
$("a").onkeydown=e=>{{if(e.key==="Enter"){{e.preventDefault();submit()}}}};
$("nx").onclick=()=>onNext();
$("mA").onclick=()=>choose("A");$("mL").onclick=()=>choose("L");
$("rep").onclick=()=>speak(.95);
$("banter-btn").onclick=()=>{{
  if(lastEs===MADRID_INTRO)return playAudioFile("../audio/lines/gandalf/madrid_intro.mp3",lastEs,0.92);
  return speakText(lastEs,0.92);
}};
$("slow").onclick=()=>{{if(S.hour>0){{S.hour--;$("slow").textContent="Hourglass ("+S.hour+")";speak(.55)}}}};
$("conj-close").onclick=hideConj;
$("tense-close").onclick=hideTense;
$("tense-btn").onclick=()=>{{
  if(!$("tense-tip").hidden){{hideTense();return}}
  showTense(cur&&cur.tense?cur.tense:"presente");
}};
$("lan").onclick=()=>{{
  if(cur&&cur.inf&&!$("conj-tip").hidden){{hideConj();return}}
  if(S.lan<=0){{$("msg").textContent="No lanterns left!";return}}
  S.lan--;
  const isV=!!(cur&&cur.inf);
  $("lan").textContent=(isV?"Lantern · Conjugations (":"Lantern (")+S.lan+")";
  if(isV){{showConj(cur);$("msg").textContent="Showing all conjugations for "+cur.inf+" ("+cur.tense+")."}}
  else $("msg").textContent=cur.s?"Hint: it starts “"+cur.en.split(" ").slice(0,2).join(" ")+"…”":"Hint: "+cur.h;
}};
const keys={{ArrowUp:[0,-1],ArrowDown:[0,1],ArrowLeft:[-1,0],ArrowRight:[1,0],w:[0,-1],s:[0,1],a:[-1,0],d:[1,0]}};
addEventListener("keydown",e=>{{
  if(mode==="ask"&&$("a").readOnly){{
    if(e.key==="Enter"){{e.preventDefault();submit();return}}
    if(e.key==="Backspace"){{e.preventDefault();pressKey("⌫");return}}
    if(e.key.length===1&&!e.ctrlKey&&!e.metaKey&&!e.altKey){{e.preventDefault();pressKey(e.key);return}}
  }}
  if(e.target.tagName==="INPUT")return;
  if(mode==="walk"&&keys[e.key]){{e.preventDefault();step(...keys[e.key])}}
  else if(mode==="move"&&"12".includes(e.key)){{e.preventDefault();choose("AL"[e.key-1])}}
}});
document.querySelectorAll("#pad button").forEach(b=>b.onclick=()=>step(...b.dataset.d.split(",").map(Number)));
// Tap-to-walk on the canvas for effortless one-handed mobile play
$("c").onclick=e=>{{
  if(mode!=="walk"||!e.clientX)return;
  const rc=$("c").getBoundingClientRect();
  const tx=(e.clientX-rc.left)/rc.width*15;
  const ty=(e.clientY-rc.top)/rc.height*10;
  const dx=tx-(hero.x+0.5),dy=ty-(hero.y+0.5);
  if(Math.abs(dx)<0.6&&Math.abs(dy)<0.6)return;
  if(Math.abs(dx)>=Math.abs(dy))step(dx>0?1:-1,0);
  else step(0,dy>0?1:-1);
}};
function start(d){{fresh();if(d&&d.S&&d.S.hp>0&&d.S.room<rooms.length){{S=d.S;if(!S.notes)S.notes={{}};const p={{...S}};enter(p.room)}}requestAnimationFrame(draw)}}
window.claude?.hot?.snapshot(()=>({{S}}));
window.claude?.hot?.ready?window.claude.hot.ready(start):start(window.claude?.hot?.data??{{}});
</script></main></body></html>
'''

out = os.path.join(root, "game/index.html")
with open(out, "w", encoding="utf-8") as f:
    f.write(html)
print(f"Wrote {out}: {len(html):,} bytes, {len(days_lines)} words, {len(uris)} sprites, {len(bg_uris)} backgrounds")
