#!/usr/bin/env python3
"""Refresh Real Madrid schedule, results, and standings inside index.html from realmadrid.com.

Usage:
  python3 update_schedule.py

Reads official men's first-team fixtures, agenda events, recent results, and standings from
realmadrid.com and rewrites only the block between SCHEDULE:BEGIN and SCHEDULE:END in index.html.
"""
import datetime, html, json, os, re, sys, time, urllib.request

APP = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'index.html')
PAGES = ('https://www.realmadrid.com/es-ES', 'https://www.realmadrid.com/es-ES/calendario')
CLASIF_URL = 'https://www.realmadrid.com/es-ES/futbol/primer-equipo-masculino/clasificacion'
BEGIN, END = '  /* SCHEDULE:BEGIN', '  /* SCHEDULE:END */\n'

COMP = {'La Liga': '西甲', 'Champions League': '欧冠', 'Copa del Rey': '国王杯', 'Supercopa de España': '西班牙超级杯',
        'Supercopa de Europa': '欧洲超级杯', 'Mundial de Clubes': '世俱杯'}
ROUND = {'Dieciseisavos de final': '', 'Octavos de final': '八分之一决赛', 'Cuartos de final': '四分之一决赛',
         'Semifinal': '半决赛', 'Semifinales': '半决赛', 'Final': '决赛'}
TEAM = {'Real Madrid': '皇马', 'Real Ávila': '皇家阿维拉', 'Deportivo de A Coruña': '拉科鲁尼亚', 'Deportivo': '拉科鲁尼亚',
        'Getafe': '赫塔费', 'Levante': '莱万特', 'Málaga': '马拉加', 'LASK': '林茨', 'Real Betis': '贝蒂斯',
        'Shakhtar Donetsk': '顿涅茨克矿工', 'Rayo Vallecano': '巴列卡诺', 'Real Sociedad': '皇家社会',
        'Athletic Club': '毕尔巴鄂竞技', 'Sevilla': '塞维利亚', 'Valencia': '瓦伦西亚', 'Villarreal': '比利亚雷亚尔',
        'Espanyol': '西班牙人', 'Barcelona': '巴萨', 'Atlético de Madrid': '马德里竞技', 'Atlético Madrid': '马德里竞技',
        'Osasuna': '奥萨苏纳', 'Celta': '塞尔塔', 'Celta de Vigo': '塞尔塔', 'Girona': '赫罗纳', 'Mallorca': '马略卡',
        'Alavés': '阿拉维斯', 'Europa': '欧罗巴', 'París Saint-Germain': '巴黎圣日耳曼',
        'Racing de Santander': '桑坦德竞技', 'Racing': '桑坦德竞技', 'Elche': '埃尔切', 'Real Oviedo': '奥维耶多',
        'Las Palmas': '拉斯帕尔马斯', 'Leganés': '莱加内斯', 'Real Valladolid': '巴利亚多利德', 'Arsenal': '阿森纳',
        'PSV': '埃因霍温', 'Roma': '罗马', 'Leipzig': '莱比锡', 'Manchester City': '曼城', 'Liverpool': '利物浦',
        'Bayern': '拜仁慕尼黑', 'Bayern Múnich': '拜仁慕尼黑', 'PSG': '巴黎圣日耳曼', 'Inter': '国际米兰',
        'Juventus': '尤文图斯', 'Milan': 'AC米兰', 'Chelsea': '切尔西', 'Benfica': '本菲卡', 'AEK Atenas': '雅典AEK'}

MATCH = re.compile(r'"name":"([^"]{2,40})"\},"subtitle":(?:null|"[^"]*"),"description":\{"plaintext":"([^"]+)"\},'
                   r'"week":(null|"[^"]*"),"weekAsText":(?:null|"[^"]*"),"dateTime":"([^"]+)","dateTxt":(?:null|"[^"]*"),'
                   r'"isScheduled":(true|false),"status":"([^"]+)"')
EVENT = re.compile(r'"title":"([^"]{2,80})","subtitle":(null|"[^"]*"),"squad":\{.{0,400}?"squadLabel":(null|"[^"]*").{0,300}?\},'
                   r'"dateTime":"([^"]+)","dateTxt":(?:null|"[^"]*"),"eventLocation":(null|"[^"]*")', re.S)


def js(s):
    return "'" + s.replace('\\', '\\\\').replace("'", "\\'").replace('\n', ' ').replace('<', '').replace('>', '') + "'"


def fetch():
    text = ''
    for url in PAGES:
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        text += html.unescape(urllib.request.urlopen(req, timeout=40).read().decode('utf-8', 'ignore'))
    return text


def describe_event(title, sub):
    t, s = title.lower(), (sub or '').lower()
    if 'entrenamiento' in t:
        head, zh = '训练日', '训练'
        if 'puerta cerrada' in s or 'cerrado' in s:
            note = '闭门训练'
        elif 'solo para la prensa' in s or 'medios' in s:
            m = re.search(r'(\d+)\s*minutos', s)
            note = '只对媒体开放' + (' %s 分钟' % m.group(1) if m else '')
        elif 'abierto' in s or 'puertas abiertas' in s:
            note = '公开训练'
        else:
            note = ''
    elif 'rueda de prensa' in t:
        head, zh, note = '发布会日', '新闻发布会', ''
    else:
        head, zh, note = '球队活动日', '球队活动', ''
    return head, zh, note


def build(text, today):
    unknown, fixtures, events = set(), {}, {}
    for comp, desc, week, when, sched, status in MATCH.findall(text):
        if comp not in COMP or ' vs ' not in desc or re.search(r'Real Madrid (II|III|U19|C)\b', desc):
            continue
        if status == 'finished' or when[:10] < today:
            continue
        home, away = [x.strip() for x in desc.split(' vs ', 1)]
        if 'Real Madrid' not in (home, away):
            continue
        for name in (home, away):
            if name not in TEAM:
                unknown.add(name)
        c = COMP[comp] + ROUND.get(week.strip('"'), '')
        t = when[:19] + 'Z' if sched == 'true' else when[:10]
        fixtures[when[:10] + home + away] = (t, c, TEAM.get(home, home), TEAM.get(away, away), 1 if sched == 'true' else 0)
    for title, sub, label, when, loc in EVENT.findall(text):
        label = label.strip('"')
        if 'Primer Equipo' not in label or 'Fútbol' not in label or 'Femenino' in label or when[:10] < today:
            continue
        sub, loc = ('' if sub == 'null' else sub.strip('"')), ('' if loc == 'null' else loc.strip('"'))
        head, zh, note = describe_event(title, sub)
        events[when + title] = (when[:19] + 'Z', title, sub, loc, head, zh, note)
    return sorted(fixtures.values()), sorted(events.values()), sorted(unknown)


def clean_scorers(raw):
    out = []
    if not raw or raw == 'null':
        return out
    for item in re.findall(r'"((?:[^"\\]|\\.)*)"', raw):
        item = re.sub(r'\\u003[cC]', '<', item)
        item = re.sub(r'\\u003[eE]', '>', item)
        pen, own = 'penalty' in item.lower(), 'own' in item.lower()
        item = re.sub(r',?\s*<[^>]*>', '', item).strip().rstrip(',').strip()
        m = re.match(r"(.+?),\s*([\d+]+)'", item)
        if m:
            out.append("%s %s'%s" % (m.group(1).strip(), m.group(2), '（点球）' if pen else '（乌龙）' if own else ''))
        elif item:
            out.append(item)
    return out


def results(text):
    res, hits = {}, list(MATCH.finditer(text))
    for n, m in enumerate(hits):
        comp, desc, week, when, sched, status = m.groups()
        if status != 'finished' or comp not in COMP or ' vs ' not in desc or re.search(r'Real Madrid (II|III|U19|C)\b', desc):
            continue
        home, away = [x.strip() for x in desc.split(' vs ', 1)]
        if 'Real Madrid' not in (home, away):
            continue
        end = hits[n + 1].start() if n + 1 < len(hits) else len(text)
        seg = text[m.end():min(end, m.end() + 6000)]

        def field(key):
            x = re.search('"' + key + r'":(null|"[^"]*"|\[[^\]]*\])', seg)
            return x.group(1) if x else 'null'
        hs, aw = field('homeTeamScoreTotal').strip('"'), field('awayTeamScoreTotal').strip('"')
        if not (hs.isdigit() and aw.isdigit()):
            continue
        hp, ap = field('homeTeamPenaltiesScoreTotal').strip('"'), field('awayTeamPenaltiesScoreTotal').strip('"')
        pens = (int(hp), int(ap)) if hp.isdigit() and ap.isdigit() else None
        res[when[:10] + home + away] = (when[:19] + 'Z', COMP[comp] + ROUND.get(week.strip('"'), ''), TEAM.get(home, home),
                                        TEAM.get(away, away), int(hs), int(aw), pens, clean_scorers(field('homeScorers')),
                                        clean_scorers(field('awayScorers')), 'h' if home == 'Real Madrid' else 'a')
    return sorted(res.values())[-3:]


def standings():
    try:
        req = urllib.request.Request(CLASIF_URL, headers={'User-Agent': 'Mozilla/5.0'})
        body = html.unescape(urllib.request.urlopen(req, timeout=40).read().decode('utf-8', 'ignore'))
        m = re.search(r'<script id="ng-state" type="application/json">(.*?)</script>', body, re.S)
        if not m:
            return []
        data = json.loads(m.group(1))
    except Exception as e:
        print('standings fetch skipped:', e)
        return []
    out = []
    for v in data.values():
        if not (isinstance(v, dict) and isinstance(v.get('b'), dict) and isinstance(v['b'].get('data'), dict)):
            continue
        sl = v['b']['data'].get('seasonList')
        if not sl or not sl.get('items'):
            continue
        sq = (sl['items'][0] or {}).get('squad') or {}
        cls = sq.get('classification') or []
        if not cls:
            continue
        for c in cls:
            cname = ((c.get('competition') or {}).get('name') or '').strip()
            if cname not in COMP:
                continue
            ranks = c.get('squadsRanks') or []
            rm = next((r for r in ranks if (r.get('contestant') or {}).get('name') == 'Real Madrid'), None)
            if not rm or not str(rm.get('rank', '')).isdigit():
                continue
            pos, pts = int(rm['rank']), int(rm.get('points') or 0)
            p, w, d, l = int(rm.get('matchesPlayed') or 0), int(rm.get('matchesWon') or 0), int(rm.get('matchesDrawn') or 0), int(rm.get('matchesLost') or 0)
            gd = str(rm.get('goalDifference') or '')
            gap, ref = 0, ''
            if pos == 1 and len(ranks) > 1:
                r2 = ranks[1]
                gap = pts - int(r2.get('points') or 0)
                r2n = (r2.get('contestant') or {}).get('name') or ''
                ref = TEAM.get(r2n, r2n)
            elif pos > 1 and ranks:
                r1 = ranks[0]
                gap = pts - int(r1.get('points') or 0)
                r1n = (r1.get('contestant') or {}).get('name') or ''
                ref = TEAM.get(r1n, r1n)
            out.append((COMP[cname], pos, pts, p, w, d, l, gd, gap, ref))
        if out:
            break
    return out


def block(fixtures, events, today, res=(), stands=()):
    out = [BEGIN + ' (written by update_schedule.py; do not edit by hand)\n',
           "     Men's first team, from realmadrid.com. t is the kick-off in UTC when confirmed (ok: 1), otherwise only the\n",
           "     approximate date (ok: 0). The page shows times in the viewer's own time zone. */\n",
           '  var SCHEDULE_ASOF = %s;\n' % js(today), '  var FIXTURES = [\n']
    out.append(',\n'.join('    { t: %s, c: %s, h: %s, a: %s, ok: %d }' % (js(t), js(c), js(h), js(a), ok) for t, c, h, a, ok in fixtures))
    out.append('\n  ];\n  var EVENTS = [\n')
    out.append(',\n'.join('    { t: %s, es: %s, sub: %s, loc: %s, head: %s, zh: %s, note: %s }' % tuple(js(x) for x in e) for e in events))
    out.append('\n  ];\n  /* Finished matches, newest last. hs/as: goals, hp/ap: shoot-out, hg/ag: scorers, rm: Real Madrid is h or a. */\n  var RESULTS = [\n')
    out.append(',\n'.join('    { t: %s, c: %s, h: %s, a: %s, hs: %d, as: %d, hp: %s, ap: %s, hg: [%s], ag: [%s], rm: %s }' % (
        js(t), js(c), js(h), js(a), hs, aw, pens[0] if pens else 'null', pens[1] if pens else 'null',
        ', '.join(js(x) for x in hg), ', '.join(js(x) for x in ag), js(rm)) for t, c, h, a, hs, aw, pens, hg, ag, rm in res))
    out.append('\n  ];\n  /* Standings across competitions: c, pos, pts, p/w/d/l, gd, gap (vs 2nd if 1st, else vs 1st), ref team. */\n  var STANDINGS = [\n')
    out.append(',\n'.join('    { c: %s, pos: %d, pts: %d, p: %d, w: %d, d: %d, l: %d, gd: %s, gap: %d, ref: %s }' % (
        js(c), pos, pts, p, w, d, l, js(gd), gap, js(ref)) for c, pos, pts, p, w, d, l, gd, gap, ref in stands))
    out.append('\n  ];\n' + END)
    return ''.join(out)


def main():
    today = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%d')
    text = fetch()
    fixtures, events, unknown = build(text, today)
    res = results(text)
    stands = standings()
    if not fixtures:
        print('No first-team matches found; skipping update.')
        return 2
    src = open(APP, encoding='utf-8').read()
    i, j = src.find(BEGIN), src.find(END)
    if i < 0 or j < 0 or j < i:
        print('Schedule markers not found in index.html')
        return 2
    new = src[:i] + block(fixtures, events, today, res, stands) + src[j + len(END):]
    new, _ = re.subn(r"var BUILD = '\d+';", "var BUILD = '%s';" % time.strftime('%Y%m%d%H%M%S', time.gmtime()), new, count=1)
    if new != src:
        open(APP, 'w', encoding='utf-8').write(new)
    print('Updated %s: %d fixtures, %d events, %d results, %d standings' % (today, len(fixtures), len(events), len(res), len(stands)))
    return 0


if __name__ == '__main__':
    sys.exit(main())
