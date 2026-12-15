# Genera datos.js del dashboard Boreal · Heavy Up desde la hoja "Data Boreal 2026"
# Uso: python3 datos/build_data.py   (lee datos/fb_hu.json y datos/ga_hu.json)
import json, os, collections, datetime

D = os.path.dirname(os.path.abspath(__file__))
def load(n):
    v = json.load(open(os.path.join(D, n)))
    return v['values'] if isinstance(v, dict) else v
def num(x):
    try: return float(str(x).replace(',', '')) if str(x).strip() != '' else 0.0
    except ValueError: return 0.0
def g(r, i): return r[i] if len(r) > i else ''

fb = load('fb_hu.json')
rows = fb[1:]

# --- Global diario (B:O) ---
diario = []
reach_nuevo = cpm_nuevo = frec_nuevo = 0
for r in rows:
    f = g(r, 1)
    if not f: continue
    imp = num(g(r, 4)); cpm = num(g(r, 7))
    diario.append({
        'fecha': f, 'conjunto': g(r, 2), 'alcance': num(g(r, 3)), 'impresiones': imp,
        'interacciones': num(g(r, 5)), 'reproducciones': num(g(r, 8)), 'thruplays': num(g(r, 9)),
        'clics': num(g(r, 11)), 'costo': round(cpm * imp / 1000, 2),
    })
    if num(g(r, 12)): reach_nuevo, cpm_nuevo, frec_nuevo = num(g(r, 12)), num(g(r, 13)), num(g(r, 14))
diario.sort(key=lambda x: x['fecha'])

# --- Creativos (Q:Z) ---
cre = collections.OrderedDict()
for r in rows:
    if not g(r, 17) or not g(r, 20): continue
    k = g(r, 20)
    c = cre.setdefault(k, {'anuncio': k, 'conjunto': g(r, 18), 'url': g(r, 19), 'alcance': 0, 'impresiones': 0, 'interacciones': 0, 'desde': g(r, 17), 'hasta': g(r, 17)})
    c['alcance'] = max(c['alcance'], num(g(r, 21)))
    c['impresiones'] += num(g(r, 22)); c['interacciones'] += num(g(r, 23))
    c['desde'] = min(c['desde'], g(r, 17)); c['hasta'] = max(c['hasta'], g(r, 17))

# --- Audiencia (AB:AQ) ---
def bloque(ci, cn, cr, cimp):
    out = collections.OrderedDict()
    for r in rows:
        n = g(r, cn)
        if not n: continue
        o = out.setdefault(n, [0, 0]); o[0] += num(g(r, cr)); o[1] += num(g(r, cimp))
    return [{'nombre': k, 'alcance': v[0], 'impresiones': v[1]} for k, v in out.items()]
genero = bloque(28, 29, 30, 31)
edad = bloque(33, 34, 35, 36)
region = bloque(38, 39, 40, 41)

ga = load('ga_hu.json')
gr = ga[1:]
yd, yt_u, yt_f, yt_c = [], 0, 0, 0
for r in gr:
    if not g(r, 1): continue
    yd.append({'fecha': g(r, 1), 'usuarios': num(g(r, 3)), 'impresiones': num(g(r, 4)), 'views': num(g(r, 5)),
               'costo': round(num(g(r, 7)), 2), 'clics': num(g(r, 8))})
    if num(g(r, 13)): yt_u, yt_f, yt_c = num(g(r, 13)), num(g(r, 11)), num(g(r, 12))
yd.sort(key=lambda x: x['fecha'])
yt_activo = len(yd) > 0
vids = collections.OrderedDict()
for r in gr:
    if not g(r, 16) or not g(r, 18): continue
    v = vids.setdefault(g(r, 18), {'id': g(r, 18), 'url': g(r, 17), 'views': 0, 'impresiones': 0})
    v['views'] += num(g(r, 19)); v['impresiones'] += num(g(r, 21)); v['costo'] = round(v.get('costo', 0) + num(g(r, 19)) * num(g(r, 20)), 2)
    v['desde'] = min(v.get('desde', g(r, 16)), g(r, 16)); v['hasta'] = max(v.get('hasta', g(r, 16)), g(r, 16))
# Títulos de los videos (oEmbed de YouTube, guardados en datos/yt_titulos.json)
TP = os.path.join(D, 'yt_titulos.json')
tit = json.load(open(TP)) if os.path.exists(TP) else {}
for vid in vids:
    if vid not in tit:
        try:
            import urllib.request
            u = 'https://www.youtube.com/oembed?format=json&url=https://www.youtube.com/watch?v=' + vid
            tit[vid] = json.load(urllib.request.urlopen(u, timeout=10))['title']
        except Exception:
            pass
    if vid in tit: vids[vid]['titulo'] = tit[vid]
json.dump(tit, open(TP, 'w'), ensure_ascii=False, indent=1)
def ybloque(cn, ci, cv):
    out = collections.OrderedDict()
    for r in gr:
        n = g(r, cn)
        if not n: continue
        o = out.setdefault(n, [0, 0]); o[0] += num(g(r, ci)); o[1] += num(g(r, cv))
    return [{'nombre': k, 'impresiones': v[0], 'views': v[1]} for k, v in out.items()]
y_imp = sum(d['impresiones'] for d in yd); y_cost = round(sum(d['costo'] for d in yd), 2)
y_u = yt_u or max([d['usuarios'] for d in yd] or [0])
youtube = {'activo': yt_activo, 'usuarios': y_u, 'frecuencia': yt_f or (round(y_imp / y_u, 2) if y_u else 0),
           'impresiones': y_imp, 'views': sum(d['views'] for d in yd), 'costo': y_cost,
           'cpm': yt_c or (round(y_cost / y_imp * 1000, 2) if y_imp else 0), 'clics': sum(d['clics'] for d in yd),
           'diario': yd, 'videos': list(vids.values()),
           'audiencia': {'genero': ybloque(25, 26, 27), 'edad': ybloque(30, 31, 32), 'region': ybloque(35, 36, 37)}}

imp = sum(d['impresiones'] for d in diario)
costo = round(sum(d['costo'] for d in diario), 2)
alc_max_dia = max([d['alcance'] for d in diario] or [0])
alcance = max(reach_nuevo, alc_max_dia)
ultima = max([d['fecha'] for d in diario] + [d['fecha'] for d in yd] or [''])
hoy = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=-6))).strftime('%Y-%m-%d')

data = {
    'actualizado': ultima, 'en_curso': ultima >= hoy,
    'meta': {
        'alcance': alcance, 'impresiones': imp, 'frecuencia': frec_nuevo or (round(imp / alcance, 2) if alcance else 0),
        'cpm': cpm_nuevo or (round(costo / imp * 1000, 2) if imp else 0), 'costo': costo,
        'interacciones': sum(d['interacciones'] for d in diario),
        'reproducciones': sum(d['reproducciones'] for d in diario),
        'thruplays': sum(d['thruplays'] for d in diario), 'clics': sum(d['clics'] for d in diario),
    },
    'youtube': youtube,
    'diario': diario, 'creativos': list(cre.values()),
    'audiencia': {'genero': genero, 'edad': edad, 'region': region},
}
open(os.path.join(D, '..', 'datos.js'), 'w').write('window.BH = ' + json.dumps(data, ensure_ascii=False, separators=(',', ':')) + ';\n')
print('ultima', ultima, 'imp', imp, 'costo', costo, 'alcance', alcance, 'creativos', len(cre), 'yt', yt_activo)
