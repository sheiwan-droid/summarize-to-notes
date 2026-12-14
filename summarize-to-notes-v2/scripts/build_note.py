#!/usr/bin/env python3
"""Build a self-contained, safely escaped V2 study note from JSON."""
import argparse, html, json, math, os, re, sys, tempfile
from urllib.parse import quote, urlsplit
from pathlib import Path

ALLOWED_TYPES = {"flow", "causal", "timeline", "concept", "data", "hierarchy"}
SAFE_ID = re.compile(r"^[A-Za-z][A-Za-z0-9_-]*$")
SAFE_URL = re.compile(r"^https?://", re.I)

def fail(message): raise ValueError(message)
def text(value, where):
    if not isinstance(value, str) or not value.strip(): fail(f"{where} must be a non-empty string")
    return value
def esc(value): return html.escape(str(value), quote=True)
def inline(value):
    escaped = esc(value)
    return re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", escaped)
def safe_url(value):
    if not isinstance(value, str) or not SAFE_URL.match(value) or any(ord(c) < 32 or ord(c) == 127 for c in value): return ""
    try:
        parsed = urlsplit(value)
        return value if parsed.scheme.lower() in ("http", "https") and parsed.hostname and not parsed.username and not parsed.password else ""
    except ValueError:
        return ""

def validate(d):
    if not isinstance(d, dict): fail("root must be an object")
    for key in ("source_url", "source_name", "source_type", "source_lang", "notice", "original_text", "original_status", "original_label", "default_mode"):
        if key in d and not isinstance(d[key], str): fail(f"{key} must be a string")
    if "include_vocab" in d and not isinstance(d["include_vocab"], bool): fail("include_vocab must be a boolean")
    for key in ("diagrams", "quiz", "vocab"):
        if key in d and not isinstance(d[key], list): fail(f"{key} must be an array")
    if 'diagram' in d:
        diagram=d['diagram']
        if not isinstance(diagram,dict) or not isinstance(diagram.get('steps'),list) or not diagram['steps']: fail('diagram.steps must be a non-empty array')
        if 'title' in diagram: text(diagram['title'],'diagram.title')
        for i, step in enumerate(diagram['steps']):
            if not isinstance(step,dict): fail(f'diagram.steps[{i}] must be an object')
            text(step.get('title'), f'diagram.steps[{i}].title')
            if 'sub' in step and not isinstance(step['sub'],str): fail(f'diagram.steps[{i}].sub must be a string')
            if 'tone' in step and step['tone'] not in ('neutral','bad','mid','good'): fail(f'diagram.steps[{i}].tone is invalid')
    for k in ("title", "one_liner"): text(d.get(k), k)
    points = d.get("key_points")
    if not isinstance(points, list) or not 3 <= len(points) <= 6: fail("key_points must contain 3 to 6 items")
    for i, item in enumerate(points): text(item, f"key_points[{i}]")
    sections = d.get("sections")
    if not isinstance(sections, list) or not sections: fail("sections must be a non-empty array")
    section_ids = {"original"}
    for i, section in enumerate(sections):
        if not isinstance(section, dict): fail(f"sections[{i}] must be an object")
        text(section.get("heading"), f"sections[{i}].heading")
        if "body" in section and not isinstance(section["body"], list): fail(f"sections[{i}].body must be an array")
        if not section.get("body") and not section.get("bullets"): fail(f"sections[{i}] needs body or bullets")
        for j, p in enumerate(section.get("body", [])): text(p, f"sections[{i}].body[{j}]")
        if "id" in section and (not isinstance(section["id"], str) or not SAFE_ID.fullmatch(section["id"])): fail(f"sections[{i}].id has unsafe characters")
        sid = section.get("id", f"section-{i+1}")
        if sid in section_ids: fail(f"sections[{i}].id duplicates another page id")
        section_ids.add(sid)
        if "bullets" in section:
            if not isinstance(section["bullets"], list): fail(f"sections[{i}].bullets must be an array")
            for j, item in enumerate(section["bullets"]): text(item, f"sections[{i}].bullets[{j}]")
    if d.get("default_mode", "quick") not in {"quick", "study", "source"}: fail("default_mode must be quick, study, or source")
    for i, chart in enumerate(d.get("diagrams", [])):
        if not isinstance(chart, dict) or not isinstance(chart.get("type"), str) or chart.get("type") not in ALLOWED_TYPES: fail(f"diagrams[{i}].type is invalid")
        text(chart.get("title"), f"diagrams[{i}].title")
        if not isinstance(chart.get("items"), list) or not chart["items"]: fail(f"diagrams[{i}].items must be non-empty")
        for j, item in enumerate(chart["items"]):
            if not isinstance(item, dict): fail(f"diagrams[{i}].items[{j}] must be an object")
            text(item.get("label"), f"diagrams[{i}].items[{j}].label")
            for key in ("note", "parent"):
                if key in item and not isinstance(item[key], str): fail(f"diagrams[{i}].items[{j}].{key} must be a string")
            if 'tone' in item and item['tone'] not in ('neutral','bad','mid','good'): fail(f"diagrams[{i}].items[{j}].tone is invalid")
            if chart["type"] == "data":
                v = item.get("value")
                if not isinstance(v, (int, float)) or isinstance(v, bool) or not math.isfinite(v): fail(f"diagrams[{i}].items[{j}].value must be finite")
        if chart["type"] == "hierarchy":
            labels = [item["label"] for item in chart["items"]]
            if len(set(labels)) != len(labels): fail(f"diagrams[{i}] hierarchy labels must be unique")
            parents = {item["label"]: item.get("parent", "") for item in chart["items"]}
            for label, parent in parents.items():
                if parent and parent not in parents: fail(f"diagrams[{i}] parent {parent!r} not found")
                seen = {label}
                while parent:
                    if parent in seen: fail(f"diagrams[{i}] hierarchy contains a cycle")
                    seen.add(parent); parent = parents[parent]
    for key in ("facts", "concepts", "actions"):
        if key in d and not isinstance(d[key], list): fail(f"{key} must be an array")
    for i, item in enumerate(d.get("facts", [])):
        if not isinstance(item, dict): fail(f"facts[{i}] must be an object")
        for key in ("label", "value"): text(item.get(key), f"facts[{i}].{key}")
        if "note" in item and not isinstance(item["note"], str): fail(f"facts[{i}].note must be a string")
    for i, item in enumerate(d.get("concepts", [])):
        if not isinstance(item, dict): fail(f"concepts[{i}] must be an object")
        for key in ("term", "plain", "example"): text(item.get(key), f"concepts[{i}].{key}")
        if "tag" in item and not isinstance(item["tag"], str): fail(f"concepts[{i}].tag must be a string")
    for i, action in enumerate(d.get("actions", [])): text(action, f"actions[{i}]")
    if "compare" in d:
        c=d["compare"]
        if not isinstance(c, dict): fail("compare must be an object")
        if not isinstance(c.get("headers"), list) or not c["headers"]: fail("compare.headers must be a non-empty array")
        for i, value in enumerate(c["headers"]): text(value, f"compare.headers[{i}]")
        if not isinstance(c.get("rows"), list) or not c["rows"]: fail("compare.rows must be a non-empty array")
        for i, row in enumerate(c["rows"]):
            if not isinstance(row, list) or len(row) != len(c["headers"]): fail(f"compare.rows[{i}] must match headers")
            for j, value in enumerate(row): text(value, f"compare.rows[{i}][{j}]")
        if "title" in c: text(c["title"], "compare.title")
    if "memory" in d:
        m=d["memory"]
        if not isinstance(m, dict): fail("memory must be an object")
        if "analogy" in m: text(m["analogy"], "memory.analogy")
        if "quiz" in m:
            if not isinstance(m["quiz"], list): fail("memory.quiz must be an array")
            for i, q in enumerate(m["quiz"]):
                if not isinstance(q, dict): fail(f"memory.quiz[{i}] must be an object")
                for key in ("q", "a"): text(q.get(key), f"memory.quiz[{i}].{key}")
    for i, q in enumerate(d.get("quiz", [])):
        if not isinstance(q, dict): fail(f"quiz[{i}] must be an object")
        text(q.get("question"), f"quiz[{i}].question"); text(q.get("answer"), f"quiz[{i}].answer")
        if "choices" in q:
            if not isinstance(q["choices"], list): fail(f"quiz[{i}].choices must be an array")
            for j, choice in enumerate(q["choices"]): text(choice, f"quiz[{i}].choices[{j}]")
        if 'correct_index' in q and (not isinstance(q['correct_index'],int) or isinstance(q['correct_index'],bool) or not 0 <= q['correct_index'] < len(q.get('choices',[]))): fail(f'quiz[{i}].correct_index must identify a choice')
    for i, v in enumerate(d.get("vocab", [])):
        if not isinstance(v, dict): fail(f"vocab[{i}] must be an object")
        for key in ("en", "ja", "zh", "ja_reading", "short", "detail_zh", "example"):
            if key in v and not isinstance(v[key], str): fail(f"vocab[{i}].{key} must be a string")
        if 'example_origin' in v and v['example_origin'] not in ('source', 'learning', 'unknown'): fail(f'vocab[{i}].example_origin is invalid')
        if 'example_origin' in v and not v.get('example', '').strip(): fail(f'vocab[{i}].example_origin requires an example')
    if not isinstance(d.get("original_text", ""), str): fail("original_text must be a string")

def source(d):
    u = safe_url(d.get("source_url", "")); name = esc(d.get("source_name", "未提供來源名稱"))
    link = f'<a href="{esc(u)}" target="_blank" rel="noopener noreferrer">{name} ↗</a>' if u else name
    return f'<header><h1>{esc(d["title"])}</h1><p class="source">來源：{link}</p></header>'
def section_html(d):
    out=[]
    for n, s in enumerate(d["sections"],1):
        sid=esc(s.get("id", f"section-{n}")); body="".join(f"<p>{inline(p)}</p>" for p in s.get("body", []))
        if s.get("bullets"): body += '<ul>'+''.join(f'<li>{inline(x)}</li>' for x in s['bullets'])+'</ul>'
        out.append(f'<section class="deep" id="{sid}"><h2>{esc(s["heading"])}</h2>{body}</section>')
    return "".join(out)
def charts(d):
    result=[]
    charts_list=list(d.get('diagrams',[]))
    if d.get('diagram'):
        old=d['diagram']; charts_list.insert(0,{'type':'flow','title':old.get('title','圖解'),'items':[{'label':s['title'],'note':s.get('sub',''),'tone':s.get('tone','neutral')} for s in old['steps']]})
    for c in charts_list:
        typ, items=c["type"], c["items"]
        if typ=="data":
            mx=max(abs(x["value"]) for x in items) or 1
            content="".join(f'<div class="barrow"><span>{esc(x["label"])}</span><span class="bartrack"><i class="{"negative" if x["value"] < 0 else "positive"}" style="width:{abs(x["value"])/mx*50:.2f}%"></i></span><b>{esc(x["value"])}</b></div>' for x in items)
        elif typ in {"flow","timeline"}:
            content=f'<div class="sequence sequence-{typ}">'+''.join((('<span class="seq-arrow" aria-label="接著">→</span>' if i else '')+f'<div class="node tone-{esc(x.get("tone","neutral"))}"><b>{esc(x["label"])}</b><small>{inline(x.get("note",""))}</small></div>') for i,x in enumerate(items))+"</div>"
        elif typ=="causal":
            content='<div class="causal">'+"".join(f'<div>{esc(x["label"])}<small>{inline(x.get("note",""))}</small></div>' for x in items)+"</div>"
        elif typ=="concept":
            center=items[0]; branches="".join(f'<li>{esc(x["label"])}</li>' for x in items[1:])
            content=f'<div class="concept"><b>{esc(center["label"])}</b><ul>{branches}</ul></div>'
        else:
            children={x['label']:[] for x in items}; roots=[]
            for x in items:
                (children[x['parent']] if x.get('parent') else roots).append(x)
            def tree(nodes):
                return '<ul class="tree">'+''.join(f'<li>{esc(x["label"])}'+(tree(children[x['label']]) if children[x['label']] else '')+'</li>' for x in nodes)+'</ul>'
            content=tree(roots)
        result.append(f'<section class="chart deep"><h2>{esc(c["title"])}</h2>{content}</section>')
    return "".join(result)
def legacy_blocks(d):
    parts=[]
    def table(title, headers, rows):
        head=''.join(f'<th scope="col">{esc(x)}</th>' for x in headers)
        body=''.join('<tr>'+''.join(f'<td>{inline(v)}</td>' for v in row)+'</tr>' for row in rows)
        return f'<section class="deep"><h2>{esc(title)}</h2><div class="scroll"><table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div></section>'
    if d.get('compare'):
        c=d['compare']; parts.append(table(c.get('title','對照表'),c['headers'],c['rows']))
    if d.get('facts'): parts.append(table('數字與事實',['名稱','數字或日期','補充'],[[x['label'],x['value'],x.get('note','')] for x in d['facts']]))
    if d.get('concepts'): parts.append(table('關鍵概念白話解析',['概念','白話解釋','生活例子'],[[x['term']+(' ('+x['tag']+')' if x.get('tag') else ''),x['plain'],x['example']] for x in d['concepts']]))
    m=d.get('memory',{}); memory=[]
    if m.get('analogy'): memory.append(f'<p>{inline(m["analogy"])}</p>')
    memory += [f'<details><summary>{inline(q["q"])}</summary><p>{inline(q["a"])}</p></details>' for q in m.get('quiz',[])]
    if memory: parts.append('<section class="study"><h2>記憶輔助</h2>'+''.join(memory)+'</section>')
    if d.get('actions'): parts.append('<section class="deep"><h2>行動建議</h2><ul>'+''.join(f'<li>{inline(x)}</li>' for x in d['actions'])+'</ul></section>')
    return ''.join(parts)
def vocab(d):
    # A deliberate override supports non-English/Japanese sources on request.
    language = d.get('source_lang', '').lower().replace('_', '-').split('-')[0]
    if not d.get('include_vocab', language in ('en', 'ja')):
        return ''
    rows=[]
    for index, v in enumerate(d.get('vocab', [])):
        cells=[]
        for lang in ('en', 'ja', 'zh'):
            term = v.get(lang, '')
            if lang == 'zh':
                cells.append('<td>' + esc(term) + '</td>')
                continue
            reading = '<small>' + esc(v['ja_reading']) + '</small>' if lang == 'ja' and v.get('ja_reading') else ''
            button = f'<button type="button" class="say" data-lang="{lang}" data-text="{esc(term)}"' + (' disabled' if not term else '') + f'>{esc(term)}</button>'
            if term.strip():
                base = 'https://dictionary.cambridge.org/us/search/english/direct/?q=' if lang == 'en' else 'https://jisho.org/search/'
                url = base + quote(term, safe='')
                label = '查英文詞典' if lang == 'en' else '查日文字典'
                button += f' <a class="dictionary" href="{esc(url)}" target="_blank" rel="noopener noreferrer" aria-label="{label}：{esc(term)}">{label} ↗</a>'
            cells.append('<td>' + button + reading + '</td>')
        labels = {'source': '來源例句', 'learning': '學習例句', 'unknown': '例句（來源未標明）'}
        example = v.get('example', '')
        example_html = ('<br><b>' + labels[v.get('example_origin', 'unknown')] + '：</b>' + esc(example)) if example else ''
        rows.append(f'<tr class="vrow"><td><button type="button" class="vexpand" aria-expanded="false" aria-controls="vdetail-{index}" aria-label="展開或收合詳細解釋">＋</button></td>{"".join(cells)}<td>{inline(v.get("short", ""))}</td></tr><tr id="vdetail-{index}" class="vdetail" hidden><td colspan="5"><b>中文解釋：</b>{inline(v.get("detail_zh", v.get("zh", "")))}{example_html}</td></tr>')
    return "" if not rows else '<section class="study"><h2>英日中單字與例句</h2><p>點英文或日文播放發音並展開解釋；＋只展開解釋。字典連結須連網，僅在點擊時開啟。</p><p id="speech-status" role="status" aria-live="polite"></p><div class="scroll"><table><thead><tr><th>詳情</th><th>英文</th><th>日文</th><th>中文</th><th>簡短解釋</th></tr></thead><tbody>'+"".join(rows)+"</tbody></table></div></section>"
def quiz(d):
    items=[]
    for i,q in enumerate(d.get("quiz",[])):
        choices="".join(f'<label><input type="radio" name="quiz-{i}" value="{j}"> {esc(x)}</label>' for j,x in enumerate(q.get("choices",[])))
        entry=('<fieldset><legend>選擇答案</legend>'+choices+'</fieldset>' if choices else f'<label>你的回答 <textarea rows="2" aria-label="第 {i+1} 題你的回答"></textarea></label>')
        correct=esc(q['correct_index']) if 'correct_index' in q else ''
        items.append(f'<article class="quiz study" data-correct="{correct}"><h3>{inline(q["question"])}</h3>{entry}<button type="button" class="check-answer">核對答案</button><p class="feedback" role="status" aria-live="polite"></p><details><summary>查看參考答案</summary><p>{inline(q["answer"])}</p></details></article>')
    return "" if not items else '<section class="study"><h2>互動式記憶測驗</h2>'+"".join(items)+"</section>"
def original(d):
    raw=d.get("original_text", ""); status=d.get("original_status", "未提供可保存的完整原文。")
    escaped = esc(raw).replace("\r", "&#13;")
    if escaped.startswith("\n"): escaped = "&#10;" + escaped[1:]
    content=f'<pre>{escaped}</pre>' if raw else f'<p>{esc(status)}</p>'
    label = esc(d.get('original_label', '完整原文（預設收合）'))
    return f'<section id="original" class="original source-mode"><h2>原文查閱</h2><details><summary>{label}</summary>{content}</details></section>'

TEMPLATE = '''<!doctype html><html lang="zh-Hant"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{title}</title><style>
:root{{--bg:#f7f7f5;--fg:#17211e;--card:#fff;--accent:#0c7156;--line:#d4ddd8;font-size:16px}}[data-theme="dark"]{{--bg:#151b19;--fg:#ecf3ef;--card:#202825;--accent:#74d9b6;--line:#415049}}*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--fg);font:1rem/1.65 system-ui,"Microsoft JhengHei",sans-serif}}main{{max-width:900px;margin:auto;padding:1rem}}header,section{{background:var(--card);padding:1rem 1.2rem;margin:.75rem 0;border:1px solid var(--line);border-radius:12px}}h1{{margin:0;font-size:1.55rem}}h2{{font-size:1.12rem;color:var(--accent)}}.source,small{{color:#66756f}}a{{color:var(--accent)}}nav{{position:sticky;top:0;background:var(--bg);padding:.5rem 0;display:flex;gap:.4rem;flex-wrap:wrap;z-index:2}}button{{font:inherit;padding:.35rem .65rem;border:1px solid var(--line);border-radius:7px;background:var(--card);color:var(--fg);cursor:pointer}}button.active{{background:var(--accent);color:#fff}}.quick{{border-left:5px solid var(--accent)}}.mode-source .quick,.mode-quick .deep,.mode-quick .study,.mode-quick .source-mode,.mode-source .deep,.mode-source .study{{display:none}}.sequence{{display:flex;gap:.5rem;overflow:auto}}.node,.causal div,.concept,.tree{{border:1px solid var(--line);padding:.6rem;border-radius:8px;min-width:9rem}}.node small,.causal small{{display:block}}.causal{{display:flex;gap:.5rem;flex-wrap:wrap}}.causal div:not(:last-child)::after{{content:'→';float:right;color:var(--accent)}}.concept ul{{margin:.4rem 0 0}}.barrow{{display:grid;grid-template-columns:7rem 1fr 4rem;gap:.5rem;align-items:center;margin:.35rem 0}}.barrow i{{height:1rem;background:var(--accent);border-radius:3px}}table{{border-collapse:collapse;width:100%}}th,td{{border:1px solid var(--line);padding:.45rem;text-align:left;vertical-align:top}}.scroll{{overflow:auto}}.say{{border:0;padding:0;color:var(--accent);text-decoration:underline}}.quiz p{{background:#e3f5ee;padding:.5rem}}[data-theme="dark"] .quiz p{{background:#173a2d}}pre{{white-space:pre-wrap;word-break:break-word;font:inherit}}details summary{{cursor:pointer;font-weight:bold}}@media(max-width:600px){{main{{padding:.5rem}}header,section{{padding:.75rem}}.barrow{{grid-template-columns:5rem 1fr 3rem}}}}@media print{{nav,.reveal,.choice,.say{{display:none!important}}body{{background:#fff;color:#000}}header,section{{border:0;margin:0;padding:.4rem 0}}.mode-quick .deep,.mode-quick .study,.mode-quick .source-mode,.mode-source .quick,.mode-source .deep,.mode-source .study{{display:block}}}}
</style></head><body><main>{source}<nav aria-label="閱讀與工具"><button data-mode="quick">快速閱讀</button><button data-mode="study">學習模式</button><button data-mode="source">原文模式</button><button id="font">字體＋</button><button id="theme">深色模式</button><button data-print="summary">列印摘要</button><button data-print="all">列印完整筆記</button><button data-print="original">列印原文</button></nav>{notice}<section class="quick"><h2>一句話掌握</h2><p>{one}</p><h2>關鍵重點</h2><ol>{points}</ol></section><section class="quick"><h2>快速目錄</h2>{toc}</section>{charts}{sections}{vocab}{quiz}{original}</main><script>const root=document.documentElement;function mode(m){{root.className='mode-'+m;document.querySelectorAll('[data-mode]').forEach(b=>b.classList.toggle('active',b.dataset.mode===m))}}document.querySelectorAll('[data-mode]').forEach(b=>b.onclick=()=>mode(b.dataset.mode));mode('{mode}');document.querySelector('#font').onclick=()=>{{let n=parseFloat(getComputedStyle(root).fontSize);root.style.fontSize=(n>=21?16:n+1)+'px'}};document.querySelector('#theme').onclick=()=>root.dataset.theme=root.dataset.theme?'':'dark';document.querySelectorAll('.reveal').forEach(b=>b.onclick=()=>b.nextElementSibling.hidden=!b.nextElementSibling.hidden);document.querySelectorAll('.choice').forEach(b=>b.onclick=()=>b.classList.toggle('active'));document.querySelectorAll('.say').forEach(b=>b.onclick=()=>{{if(!b.dataset.text)return;let u=new SpeechSynthesisUtterance(b.dataset.text);u.lang=b.dataset.lang==='ja'?'ja-JP':b.dataset.lang==='en'?'en-US':'zh-TW';speechSynthesis.cancel();speechSynthesis.speak(u)}});document.querySelectorAll('[data-print]').forEach(b=>b.onclick=()=>{{root.className=b.dataset.print==='summary'?'mode-quick':b.dataset.print==='original'?'mode-source':'mode-study';print()}});</script></body></html>'''

def build(d):
    toc="<ul>"+"".join(f'<li><a href="#{esc(s.get("id",f"section-{i}"))}">{esc(s["heading"])}</a></li>' for i,s in enumerate(d["sections"],1))+"</ul>"
    page = TEMPLATE.format(title=esc(d["title"]),source=source(d),notice=(f'<p class="notice">⚠ {esc(d["notice"])}</p>' if d.get("notice") else ""),one=inline(d["one_liner"]),points="".join(f'<li>{inline(x)}</li>' for x in d["key_points"]),toc=toc,charts=charts(d),sections=section_html(d),vocab=vocab(d),quiz=quiz(d),original=original(d),mode=esc(d.get("default_mode","quick")))
    page = page.replace('<section class="quick"><h2>快速目錄</h2>', '<section class="toc"><h2>快速目錄</h2>')
    # Place the directory immediately before the detailed sections, after diagrams.
    toc_section = '<section class="toc"><h2>快速目錄</h2>' + toc + '</section>'
    chart_markup = charts(d)
    page = page.replace(toc_section + chart_markup, chart_markup + toc_section, 1)
    page = page.replace('<section id="original"', legacy_blocks(d) + '<section id="original"')
    old_speech = "document.querySelectorAll('.say').forEach(b=>b.onclick=()=>{if(!b.dataset.text)return;let u=new SpeechSynthesisUtterance(b.dataset.text);u.lang=b.dataset.lang==='ja'?'ja-JP':b.dataset.lang==='en'?'en-US':'zh-TW';speechSynthesis.cancel();speechSynthesis.speak(u)});"
    page = page.replace(old_speech, '')
    old_print = "document.querySelectorAll('[data-print]').forEach(b=>b.onclick=()=>{root.className=b.dataset.print==='summary'?'mode-quick':b.dataset.print==='original'?'mode-source':'mode-study';print()});"
    page = page.replace(old_print, '')
    extra_style = '<style>.sequence{align-items:center}.seq-arrow{font-size:1.5rem;color:var(--accent)}.tone-bad{border:2px solid #c65b44}.tone-mid{border:2px solid #ba8d24}.tone-good{border:2px solid #20855c}.bartrack{display:block;position:relative;height:1rem;background:linear-gradient(to right,transparent 49.7%,var(--fg) 49.7%,var(--fg) 50.3%,transparent 50.3%)}.bartrack i{position:absolute;top:0}.bartrack i.negative{right:50%;background:#c65b44}.bartrack i.positive{left:50%}.tree .tree{border:0;margin-left:1rem;min-width:0}@media screen{.mode-source .quick{display:block}.mode-source .toc{display:block}nav{position:static}section[id]{scroll-margin-top:1rem}button:focus-visible,a:focus-visible,summary:focus-visible{outline:3px solid var(--accent);outline-offset:2px}body{overflow-wrap:anywhere}[data-theme="dark"] .source,[data-theme="dark"] small{color:#b8c9c1}[data-theme="dark"] button.active{color:#10231d}.scroll table{min-width:600px}}</style>'
    page = page.replace('</head>', extra_style + '</head>')
    page = page.replace('</head>', '<style>.quiz fieldset{border:1px solid var(--line);border-radius:8px;margin:.5rem 0}.quiz fieldset label{display:block;padding:.35rem}.quiz textarea{display:block;width:100%;max-width:100%;font:inherit}.quiz .feedback:empty{display:none}.vdetail[hidden]{display:none}.vrow small{display:block}</style></head>')
    page = page.replace('</head>', '''<style>@media print{
      nav,.toc,.vexpand,#speech-status,.check-answer,.feedback{display:none!important}
      html[data-print-scope] main>section{display:none!important}
      html[data-print-scope="summary"] main>section.quick{display:block!important}
      html[data-print-scope="all"] main>section:not(.original):not(.toc){display:block!important}
      html[data-print-scope="original"] main>section.original{display:block!important}
      html[data-print-scope="all"] .quiz.study{display:block!important}
      html[data-print-scope="all"] .say{display:inline!important;color:#000!important;text-decoration:none}
      html[data-print-scope="all"] .scroll,html[data-print-scope="all"] .sequence{overflow:visible!important}
      html[data-print-scope="all"] .vdetail[hidden]{display:table-row!important}
      body{background:#fff!important;color:#000!important}a,h1,h2,h3,small,.source{color:#000!important}
      section,article,tr{break-inside:avoid}pre{white-space:pre-wrap;overflow-wrap:anywhere}
    }</style></head>''')
    extra_script = '''<script>document.querySelectorAll('.toc a').forEach(function(link){link.addEventListener('click',function(){document.querySelector('[data-mode="study"]').click()})});document.querySelectorAll('[data-mode]').forEach(function(button){button.setAttribute('aria-pressed',button.classList.contains('active')?'true':'false');button.addEventListener('click',function(){document.querySelectorAll('[data-mode]').forEach(function(b){b.setAttribute('aria-pressed',b.classList.contains('active')?'true':'false')})})});
function expandVocab(row,open){const button=row.querySelector('.vexpand');const detail=document.getElementById(button.getAttribute('aria-controls'));detail.hidden=!open;button.setAttribute('aria-expanded',String(open));button.textContent=open?'－':'＋'}
document.querySelectorAll('.vexpand').forEach(b=>b.addEventListener('click',()=>expandVocab(b.closest('.vrow'),b.getAttribute('aria-expanded')!=='true')));
let speechRequest=0;
document.querySelectorAll('.say').forEach(b=>b.addEventListener('click',()=>{
  expandVocab(b.closest('.vrow'),true);
  const status=document.getElementById('speech-status'), synth=window.speechSynthesis;
  const language=b.dataset.lang, target={en:'en-US',ja:'ja-JP'}[language], name={en:'英文',ja:'日文'}[language];
  const request=++speechRequest;
  if(!synth||typeof window.SpeechSynthesisUtterance!=='function'){status.textContent='此瀏覽器不支援語音播放。';return}
  function chooseVoice(){const voices=synth.getVoices();const matched=voices.filter(v=>typeof v.lang==='string'&&(v.lang.toLowerCase()===language||v.lang.toLowerCase().startsWith(language+'-')));return matched.find(v=>v.lang.toLowerCase()===target.toLowerCase()&&v.localService)||matched.find(v=>v.localService)||matched.find(v=>v.lang.toLowerCase()===target.toLowerCase())||matched[0]}
  function speak(){if(request!==speechRequest)return;let voice;try{voice=chooseVoice()}catch(e){status.textContent='無法讀取裝置語音清單。';return}if(!voice){status.textContent='此裝置目前沒有可用的'+name+'語音；離線使用需安裝對應的本機語音，並確認瀏覽器支援。';return}
    try{const u=new SpeechSynthesisUtterance(b.dataset.text);u.lang=voice.lang;u.voice=voice;let started=false;u.onstart=()=>{if(request===speechRequest){started=true;status.textContent='正在播放'+name+'發音。'}};u.onend=()=>{if(request===speechRequest)status.textContent=name+'發音播放完成。'};u.onerror=()=>{if(request===speechRequest)status.textContent=name+'發音播放失敗；請檢查裝置語音、網路與瀏覽器設定。'};synth.cancel();status.textContent='正在準備'+name+'發音…';synth.speak(u);setTimeout(()=>{if(request===speechRequest&&!started&&status.textContent.startsWith('正在準備'))status.textContent=name+'發音未開始；請檢查裝置語音與瀏覽器設定。'},3000)}catch(e){status.textContent='語音播放失敗，請檢查裝置語音設定。'}
  }
  let voice;try{voice=chooseVoice()}catch(e){status.textContent='無法讀取裝置語音清單。';return}
  if(voice){speak();return}
  status.textContent='正在載入'+name+'語音…';let done=false;
  function finish(){if(done)return;done=true;if(typeof synth.removeEventListener==='function')synth.removeEventListener('voiceschanged',finish);speak()}
  if(typeof synth.addEventListener==='function')synth.addEventListener('voiceschanged',finish,{once:true});
  setTimeout(finish,1200);
}));
document.querySelectorAll('.check-answer').forEach(b=>b.addEventListener('click',()=>{const q=b.closest('.quiz'),selected=q.querySelector('input:checked'),area=q.querySelector('textarea'),feedback=q.querySelector('.feedback');if(selected){feedback.textContent=q.dataset.correct===''?'已記錄選擇，請查看參考答案自行核對。':(selected.value===q.dataset.correct?'答對了！':'答錯了，請查看參考答案。')}else if(area&&area.value.trim()){feedback.textContent='已記錄回答，請查看參考答案自行核對。'}else{feedback.textContent='請先作答，再核對答案。'}}));
let printDetails=null;function preparePrint(scope){if(printDetails!==null)return;root.dataset.printScope=scope;printDetails=Array.from(document.querySelectorAll('details')).map(d=>[d,d.open]);if(scope==='original'){document.querySelectorAll('#original details').forEach(d=>d.open=true)}else if(scope==='all'){document.querySelectorAll('main details:not(#original details)').forEach(d=>d.open=true)}}function restorePrint(){if(printDetails===null)return;printDetails.forEach(([d,wasOpen])=>d.open=wasOpen);printDetails=null;delete root.dataset.printScope}window.addEventListener('beforeprint',()=>preparePrint('all'));window.addEventListener('afterprint',restorePrint);document.querySelectorAll('[data-print]').forEach(b=>b.addEventListener('click',()=>{preparePrint(b.dataset.print);try{window.print()}catch(e){restorePrint();throw e}}));</script>'''
    page = page.replace('</body>', extra_script + '</body>')
    # Keep the existing mode and print machinery while presenting a smaller toolbar.
    old_nav = '<nav aria-label="閱讀與工具"><button data-mode="quick">快速閱讀</button><button data-mode="study">學習模式</button><button data-mode="source">原文模式</button><button id="font">字體＋</button><button id="theme">深色模式</button><button data-print="summary">列印摘要</button><button data-print="all">列印完整筆記</button><button data-print="original">列印原文</button></nav>'
    options = ''.join(f'<option value="{esc(s.get("id", f"section-{i}"))}">{esc(s["heading"])}</option>' for i, s in enumerate(d['sections'], 1))
    new_nav = ('<nav aria-label="閱讀與工具"><button type="button" data-mode="study">學習模式</button>'
               '<select id="toc-select" aria-label="快速目錄"><option value="">選擇章節</option>' + options + '</select>'
               '<button type="button" data-mode="source">原文</button>'
               '<span class="tool-group" role="group" aria-label="字體大小"><span>字體</span><span class="stacked-controls"><button type="button" id="font" aria-label="放大字體">＋</button><button type="button" id="font-smaller" aria-label="縮小字體">−</button></span></span>'
               '<span class="tool-group" role="group" aria-label="背景"><span>背景</span><span class="stacked-controls"><button type="button" id="theme-light" aria-label="淺色背景">白</button><button type="button" id="theme" aria-label="深色背景">黑</button></span></span><button type="button" data-print="all">列印筆記</button></nav>')
    page = page.replace(old_nav, new_nav)
    page = page.replace('<main>' + source(d) + new_nav, '<main>' + new_nav + source(d), 1)
    page = page.replace('nav{position:static}', 'nav{position:sticky;top:0}')
    page = page.replace("mode('" + esc(d.get('default_mode','quick')) + "');", "mode('study');")
    page = page.replace("root.style.fontSize=(n>=21?16:n+1)+'px'", "root.style.fontSize=Math.min(26,n+1)+'px'")
    ui_style = '''<style>@media screen{nav{position:sticky;top:8px;z-index:10;align-items:center;justify-content:center;padding:.5rem;border:1px solid var(--line);border-radius:18px;background:var(--card);box-shadow:0 6px 20px rgba(0,0,0,.18)}nav label{font-weight:600}nav select{font:inherit;max-width:13rem;padding:.35rem;border:1px solid var(--line);border-radius:7px;background:var(--card);color:var(--fg)}.font-controls{display:inline-flex;align-items:center;gap:.25rem}.mode-study .original{display:none}section[id]{scroll-margin-top:10rem}html{scroll-padding-top:10rem}@media(max-width:600px){nav{max-height:38vh;overflow:auto;border-radius:14px}nav select{max-width:11rem}}}</style>'''
    page = page.replace('</head>', ui_style + '</head>')
    page = page.replace('</head>', '<style>@media screen{#toc-select{width:7.5rem;max-width:7.5rem}}</style></head>')
    page = page.replace('</head>', '<style>@media screen{.mode-source .quick,.mode-source .toc{display:none}.mode-source .notice{display:none}}</style></head>')
    page = page.replace('</head>', '<style>@media screen{nav{gap:.45rem .7rem}nav>button,nav select{border-radius:10px;min-height:2.5rem}nav>button{padding:.35rem .85rem}nav .tool-group{display:inline-flex;align-items:center;gap:.35rem;font-size:.85rem;font-weight:600}.stacked-controls{display:flex;flex-direction:column;gap:2px}.stacked-controls button{font-size:.75rem;line-height:1;padding:.12rem .45rem;min-width:2rem;border-radius:5px}nav button:hover,nav select:hover{border-color:var(--accent)}} </style></head>')
    page = page.replace('</head>', '<style>.sequence .node{flex:0 0 10rem;min-width:0;overflow-wrap:anywhere;word-break:normal}.sequence .node b,.sequence .node small{display:block;white-space:normal;line-height:1.45}.sequence .node small{margin-top:.3rem}.sequence .seq-arrow{flex:0 0 auto;align-self:center}@media(max-width:600px){.sequence .node{flex-basis:9rem}}</style></head>')
    page = page.replace('</head>', '''<style>
    :root{--bg:#f3f7f5;--fg:#1e293b;--card:#fff;--accent:#1b6b56;--line:#d8e4de;font-size:16px}
    [data-theme="dark"]{--bg:#0f1715;--fg:#e2e8f0;--card:#17221f;--accent:#6ee7b7;--line:#354a42}
    body{font-family:"Noto Sans TC","PingFang TC","Microsoft JhengHei",system-ui,sans-serif;line-height:1.75}
    main{max-width:960px;padding:1rem}header,main>section{margin:.7rem 0;padding:1rem 1.15rem;box-shadow:0 1px 4px rgba(15,23,42,.06)}
    header{background:linear-gradient(135deg,#114738,#1b6b56 58%,#0e7490);color:white;border:0;padding:1.35rem}
    header h1{font-size:1.45rem;line-height:1.4}header .source,header .source a{color:#e4fff3}
    h2{margin:.1rem 0 .8rem;padding-bottom:.4rem;border-bottom:1px solid var(--line);font-size:1.12rem;line-height:1.4}
    p{margin:.65rem 0}li{margin:.35rem 0}strong{color:#12604d} [data-theme="dark"] strong{color:#a7f3d0}
    .quick{background:#e6f4ef;border-left:5px solid #1b6b56}.quick ol{padding-left:1.5rem}.quick li::marker{font-weight:bold;color:#1b6b56}
    [data-theme="dark"] .quick{background:#13382d}.notice{padding:.7rem .9rem;border-radius:9px;background:#fff4d5;color:#75470b;font-size:.9rem}
    [data-theme="dark"] .notice{background:#3b2a0c;color:#ffe0a3}.toc ul{columns:2;column-gap:2rem;padding-left:1.3rem}.toc li{break-inside:avoid}
    .node,.concept{background:#f1f8f5;border-color:#c9e2d7}.node b{color:#155a48}.node small{color:#475569}
    [data-theme="dark"] .node,[data-theme="dark"] .concept{background:#20332c;border-color:#3b5a4e}[data-theme="dark"] .node b{color:#a7f3d0}[data-theme="dark"] .node small{color:#cbd5e1}
    .quiz{border-left:3px solid #0e7490;padding:.7rem;margin:.7rem 0;background:var(--card)}.quiz h3{font-size:1rem;margin:.2rem 0 .6rem}.quiz fieldset{background:var(--bg)}
    th{background:#e6f4ef;color:#124d3d}[data-theme="dark"] th{background:#254037;color:#d1fae5}td,th{padding:.6rem}
    nav button,nav select{font-size:.9rem}nav button.active{font-weight:700}nav{backdrop-filter:blur(8px)}
    @media(max-width:600px){main{padding:.55rem}header,main>section{padding:.85rem}.toc ul{columns:1}header h1{font-size:1.3rem}}
    @media print{header{background:none!important;color:#000!important;box-shadow:none}header .source,header .source a{color:#000!important}.quick,.quiz,th{background:white!important;color:#000!important}strong{color:#000!important}}
    </style></head>''')
    page = page.replace('</head>', '''<style>
    @media screen{
      body{background:var(--bg);line-height:1.8}
      main{max-width:880px;padding:1rem 1.15rem 3rem}
      nav{justify-content:flex-start;padding:.55rem .8rem;gap:.4rem .65rem;border-radius:14px;box-shadow:0 5px 18px rgba(20,40,32,.11)}
      nav>button,nav select{font-weight:600}
      header{padding:1.7rem 1.85rem;border-radius:16px}
      header h1{max-width:24em;font-size:clamp(1.4rem,2.5vw,1.8rem);letter-spacing:.02em}
      header .source{margin-top:.8rem;font-size:.86rem;line-height:1.6}
      main>section{padding:1.35rem 1.6rem;border-radius:14px}
      main>section>h2{font-size:1.18rem;font-weight:750;letter-spacing:.02em;margin:0 0 1rem;padding:0 0 .65rem}
      main>section>p,main>section>ul,main>section>ol{max-width:42em}
      main>section>p+p{margin-top:1rem}
      .quick{border-left-width:4px;padding-left:1.5rem}
      .quick ol{display:grid;gap:.45rem}.quick li{padding-left:.25rem}
      .toc ul{list-style:none;display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:.4rem .8rem;padding:0;margin:.3rem 0;max-width:none}
      .toc li{margin:0}.toc a{display:block;padding:.55rem .7rem;border:1px solid var(--line);border-radius:8px;text-decoration:none;line-height:1.45}
      .toc a:hover{background:var(--bg);text-decoration:underline}
      .sequence{flex-wrap:wrap;overflow:visible;gap:.5rem;align-items:stretch}
      .sequence .node{flex:1 1 10rem;min-width:9rem;padding:.75rem .85rem}
      .sequence .node b{font-size:.96rem}.sequence .node small{font-size:.86rem;line-height:1.55}
      .sequence .seq-arrow{align-self:center}
      .quiz{border-radius:9px}.quiz fieldset{padding:.65rem .8rem}.quiz fieldset label{line-height:1.6}
      .scroll{border-radius:9px}table{font-size:.94rem}th{font-weight:700}
      @media(max-width:600px){main{padding:.55rem .65rem 2rem}header{padding:1.15rem}main>section{padding:1rem 1.05rem}.toc ul{grid-template-columns:1fr}.sequence{display:block}.sequence .node{margin:.35rem 0}.sequence .seq-arrow{display:block;text-align:center;line-height:1;transform:rotate(90deg)}nav{justify-content:center}}
    }
    </style></head>''')
    page = page.replace('</head>', '''<style>@media screen{
      body{line-height:1.6}main>section{padding:1rem 1.2rem;margin:.55rem 0}main>section>h2{margin-bottom:.65rem;padding-bottom:.4rem}main>section>p+p{margin-top:.65rem}p{margin:.4rem 0}li{margin:.2rem 0}.quick ol{gap:.2rem}.quiz{margin:.45rem 0;padding:.55rem}.toc ul{gap:.3rem .6rem}
      @media(max-width:600px){main>section{padding:.8rem .85rem}}
    }</style></head>''')
    page = page.replace('</head>', '''<style>@media screen{
      nav{background:#1b5747;color:#fff;border:1px solid rgba(255,255,255,.24);border-radius:999px;padding:.55rem .85rem;justify-content:space-evenly;gap:.45rem;box-shadow:0 8px 24px rgba(15,55,43,.22)}
      nav>button,nav select{background:transparent;color:#fff;border:1px solid transparent;border-radius:999px;font-weight:700;min-height:2.5rem}
      nav>button:hover,nav select:hover,nav>button:focus-visible,nav select:focus-visible{background:rgba(255,255,255,.14);border-color:rgba(255,255,255,.3)}
      nav>button.active{background:rgba(255,255,255,.17);color:#fff}
      nav select{cursor:pointer}nav select option{background:#fff;color:#17211e}
      nav .tool-group{color:#fff;font-weight:700;padding:0 .35rem;border-left:1px solid rgba(255,255,255,.22)}
      nav .stacked-controls button{background:rgba(255,255,255,.12);border:1px solid rgba(255,255,255,.18);color:#fff;font-weight:700}
      nav .stacked-controls button:hover{background:rgba(255,255,255,.25)}
      [data-theme="dark"] nav{background:#245d4d;border-color:#5b8d7d}[data-theme="dark"] nav>button.active{color:#fff}
      @media(max-width:600px){nav{border-radius:20px;padding:.55rem;justify-content:center;gap:.25rem}.tool-group{border-left:0!important}}
    }</style></head>''')
    # A single final design layer adapts the user's reference to the note's components.
    reference_style = '''<style>@media screen{
      main{max-width:960px;padding:12px 10px 36px}body{line-height:1.6;-webkit-font-smoothing:antialiased}
      header{border-radius:12px;padding:15px 16px;background:linear-gradient(135deg,#114738 0%,#1b6b56 58%,#0e7490 100%)}
      header h1{font-size:1.35rem;line-height:1.38;font-weight:800}header .source{margin:.45rem 0 0;font-size:.86rem}
      main>section{border-radius:12px;padding:13px 14px;margin:11px 0;box-shadow:0 1px 3px rgba(15,23,42,.05)}
      main>section>h2{font-size:1.05rem;font-weight:800;margin:0 0 9px;padding-bottom:6px;border-bottom:1px solid var(--line)}
      main>section>p,main>section>ul,main>section>ol{max-width:none}main>section>p{margin:.4rem 0}main>section>p+p{margin-top:.55rem}
      .quick{border-left:4px solid #1b6b56}.quick ol{gap:3px}.quick li{margin:2px 0}
      .toc ul{gap:7px 9px}.toc a{padding:7px 10px;background:var(--bg)}
      .sequence-timeline{display:flex;flex-direction:column;gap:8px}
      .sequence-timeline .node{flex:none;min-width:0;width:100%;padding:9px 12px;text-align:left;border:1px solid var(--line);border-left:4px solid var(--accent);background:var(--bg)}
      .sequence-timeline .seq-arrow{display:none}.sequence-timeline .node b{font-size:.98rem}.sequence-timeline .node small{margin-top:2px;font-size:.9rem}
      .sequence-flow{display:flex;flex-wrap:nowrap;align-items:stretch;gap:6px}.sequence-flow .node{flex:1 1 0;min-width:0;text-align:center;padding:10px 9px;border:1.5px solid var(--accent);border-radius:10px}
      table{font-size:.92rem}th,td{border:0;border-bottom:1px solid var(--line);padding:8px 10px}tbody tr:nth-child(even) td{background:var(--bg)}
      details{border:1px solid var(--line);border-radius:9px;background:var(--bg);padding:4px 12px 9px}details+details{margin-top:8px}summary{min-height:36px;padding:6px 0}
      .quiz{padding:9px 11px}.quiz fieldset label{padding:.25rem}
      @media(max-width:680px){main{padding:10px 10px 28px}.sequence-flow{display:flex;flex-direction:column}.sequence-flow .node{width:100%}.sequence-flow .seq-arrow{display:block;transform:rotate(90deg);align-self:center}.scroll table{min-width:600px}}
    }</style>'''
    page = page.replace('</head>', reference_style + '</head>')
    ui_script = '''<script>function jumpTo(section){if(!section)return;const offset=document.querySelector('nav').getBoundingClientRect().height+20;window.scrollTo({top:Math.max(0,window.scrollY+section.getBoundingClientRect().top-offset),behavior:'smooth'})}function resetDirectory(){const select=document.getElementById('toc-select');select.value='';select.style.width='';select.style.maxWidth=''}document.getElementById('font-smaller').addEventListener('click',()=>{let n=parseFloat(getComputedStyle(root).fontSize);root.style.fontSize=Math.max(12,n-1)+'px'});document.getElementById('toc-select').addEventListener('change',function(){if(!this.value)return;document.querySelector('[data-mode="study"]').click();jumpTo(document.getElementById(this.value))});document.querySelector('[data-mode="source"]').addEventListener('click',()=>{resetDirectory();const original=document.querySelector('#original details');if(original)original.open=true;jumpTo(document.getElementById('original'))});document.querySelectorAll('.toc a').forEach(link=>link.addEventListener('click',e=>{e.preventDefault();const select=document.getElementById('toc-select');select.value=link.getAttribute('href').slice(1);select.dispatchEvent(new Event('change'))}));</script>'''
    ui_script += '''<script>document.getElementById('toc-select').addEventListener('change',function(){if(this.value){this.style.width='auto';this.style.maxWidth='min(45vw, 24rem)'}});document.querySelector('[data-mode="study"]').addEventListener('click',e=>{if(e.isTrusted){resetDirectory();window.scrollTo({top:0,behavior:'smooth'})}});document.getElementById('theme').onclick=()=>root.dataset.theme='dark';document.getElementById('theme-light').onclick=()=>root.dataset.theme='';</script>'''
    # Issue 16: the selected C magazine layout, with a dark default and persistent preferences.
    magazine_style = """<style>@media screen{
      main{max-width:820px}
      header{background:transparent;color:var(--fg);border-radius:0;padding:22px 4px 10px;border:0;border-bottom:3px solid var(--accent);box-shadow:none}
      header h1{font-size:clamp(1.5rem,4vw,2rem);line-height:1.3}
      header .source,header .source a{color:var(--accent)}
      main>section:not(.quick):not(.toc){border:0;border-radius:0;border-bottom:1px solid var(--line);box-shadow:none;background:transparent;padding:18px 4px}
      main>.quick{border-radius:6px;padding:15px 18px}
      main>.toc{background:transparent;box-shadow:none}
      nav{isolation:isolate}nav:focus-within{z-index:20}
      @media(max-width:700px){main{padding:10px 12px 28px}header h1{font-size:1.5rem}main>section:not(.quick):not(.toc){padding:15px 4px}nav{max-height:none;overflow:visible}nav select{max-width:min(45vw,11rem)}}
      @media(prefers-reduced-motion:reduce){html{scroll-behavior:auto}}
    }</style>"""
    page = page.replace('</head>', magazine_style + '</head>')
    preferences = """<script>
    (()=>{
      const key='summarize-to-notes-v2-preferences';
      function load(){try{return JSON.parse(localStorage.getItem(key)||'{}')||{}}catch(e){return {}}}
      function save(){try{localStorage.setItem(key,JSON.stringify({theme:root.dataset.theme||'light',font:parseFloat(getComputedStyle(root).fontSize)}))}catch(e){}}
      const prefs=load();root.dataset.theme=prefs.theme==='light'?'':'dark';
      if(Number.isFinite(prefs.font)&&prefs.font>=12&&prefs.font<=26)root.style.fontSize=prefs.font+'px';
      ['font','font-smaller','theme','theme-light'].forEach(id=>document.getElementById(id).addEventListener('click',save));
      const select=document.getElementById('toc-select');
      const targets=Array.from(select.options).filter(option=>option.value).map(option=>document.getElementById(option.value)).filter(Boolean);
      let frame=0,lockUntil=0;
      function sync(){frame=0;if(root.classList.contains('mode-source')){select.value='';return}if(Date.now()<lockUntil)return;
        const line=document.querySelector('nav').getBoundingClientRect().bottom+24;
        let current='';for(const el of targets){if(el.getBoundingClientRect().top<=line)current=el.id;else break}select.value=current;
      }
      function queue(){if(!frame)frame=requestAnimationFrame(sync)}
      select.addEventListener('change',()=>{lockUntil=Date.now()+1000;setTimeout(queue,1050)});
      document.querySelector('[data-mode="study"]').addEventListener('click',e=>{if(e.isTrusted){lockUntil=0;queue()}});
      document.querySelector('[data-mode="source"]').addEventListener('click',()=>{lockUntil=0;select.value=''});
      window.addEventListener('scroll',queue,{passive:true});window.addEventListener('resize',queue);queue();
    })();</script>"""
    return page.replace('</body>', ui_script + preferences + '</body>')
def main():
    p=argparse.ArgumentParser();p.add_argument("content_json");p.add_argument("output_html");p.add_argument("--original-file", help="UTF-8 full source text, only when saving is permitted");a=p.parse_args()
    try:
        input_path=Path(a.content_json); output_path=Path(a.output_html)
        if input_path.resolve() == output_path.resolve() or (a.original_file and Path(a.original_file).resolve() == output_path.resolve()): fail("output must differ from input files")
        d=json.loads(input_path.read_text(encoding="utf-8"), parse_constant=lambda value: fail(f"invalid JSON constant: {value}"))
        validate(d)
        if a.original_file:
            if d.get("original_text"): fail("use either original_text or --original-file, not both")
            with open(a.original_file, encoding="utf-8", newline="") as f: d["original_text"]=f.read()
        page=build(d)
        temp_path = None
        try:
            with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", newline="", dir=output_path.parent, delete=False) as f:
                temp_path = Path(f.name)
                f.write(page)
            os.replace(temp_path, output_path)
        finally:
            if temp_path is not None and temp_path.exists(): temp_path.unlink()
    except (OSError,UnicodeError,json.JSONDecodeError,ValueError,OverflowError) as e: print(f"error: {e}",file=sys.stderr);return 2
    print(f"wrote {a.output_html}");return 0
if __name__=="__main__":raise SystemExit(main())
