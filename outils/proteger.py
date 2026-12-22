#!/usr/bin/env python3
"""Sort les données privées du tableau de bord (aucune donnée n'est écrite dans ce script).
Usage : python3 -I proteger.py <dossier du dépôt> <dossier de sortie>
Produit : <sortie>/tableau_superfitmum.html (sans données) et <sortie>/donnees_privees.json (à mettre dans
superfitmum_private/donnees_v1 ; chaque rubrique est un texte JSON, car Firebase refuse les e-mails comme clés)."""
import json, os, re, sys
src, dst = sys.argv[1], sys.argv[2]
t = open(os.path.join(src, 'tableau_superfitmum.html'), encoding='utf-8', newline='').read()
dec = json.JSONDecoder()
J = lambda o: json.dumps(o, ensure_ascii=False, separators=(',', ':'))

def rep(old, new, n=1):
    global t
    assert t.count(old) == n, (t.count(old), old[:90])
    t = t.replace(old, new)

def take(prefix, vide):
    """Lit la valeur JSON après « prefix », la remplace par « vide »."""
    global t
    assert t.count(prefix) == 1, prefix
    a = t.index(prefix) + len(prefix)
    v, b = dec.raw_decode(t, a)
    assert t[b] == ';', (prefix, t[b:b + 20])
    t = t[:a] + vide + t[b:]
    return v

def fichier(nom):
    s = open(os.path.join(src, nom), encoding='utf-8').read()
    return dec.raw_decode(s, s.index('=') + 1)[0]

P = {}
P['fin'] = {'pro25': take('var FIN_SEED_PRO_2025 = ', 'null'), 'a26': take('var FIN_SEED_2026 = ', 'null'), 'tx26': take('var FIN_TX26 = ', '[]')}
P['pil'] = take('var ASSO_STRIPE_PIL = ', '[]')
P['hist'] = take('var HIST_CONV = ', '[]')
vt0 = take('\nvar VT=', '[]')
m = re.search(r"var VT_EM=(\{[^\n]*?\});", t); em0 = json.loads(m.group(1).replace("'", '"'))
t = t[:m.start(1)] + '{}' + t[m.end(1):]
P['stripe'] = fichier('asso_stripe_data.js')
P['vt'] = fichier('vt_data.js')
P['vt']['emails'] = {**em0, **P['vt'].get('emails', {})}
m = re.search(r"var SFMB_DEFAULT_CLIENTS = \[(.*?)\]\.map\(", t, re.S)
P['fact'] = [dict(client=a, month=b, year=int(c), amount=float(d), status=e, datePaid='', notes='')
             for a, b, c, d, e in re.findall(r"client: '([^']*)',\s*month: '(\d+)', year: (\d+), amount: ([\d.]+),\s*status: '([^']*)', datePaid: '', notes: ''", m.group(1))]
assert len(P['fact']) == m.group(1).count('client:')
t = t[:m.start()] + 'var SFMB_DEFAULT_CLIENTS = [].map(' + t[m.end():]

# ── Chiffres et noms écrits dans des phrases ──
m = re.search(r"et <b>([\d ]+ €)</b> vers le livret ; 2026", t); P['fin']['livret25'] = m.group(1)
rep(m.group(0), "et <b>' + esc(FIN_TXT.livret25 || '…') + '</b> vers le livret ; 2026")
m = re.search(r"de pension \(([^)]+)\), <b>", t); P['fin']['pension'] = m.group(1)
rep(m.group(0), "de pension' + (FIN_TXT.pension ? ' (' + esc(FIN_TXT.pension) + ')' : '') + ', <b>")
rep("var FIN_LAST = 21;", "var FIN_TXT = {};\n  var FIN_LAST = 21;")
m = re.search(r"var SEED = \[(\[[^\]]*\], \[[^\]]*\], )\['concretiser'", t)
t = t[:m.start(1)] + t[m.end(1):]
rep("id: 'seed' + (i + 1), zone: x[0]", "id: 'seed' + (i + 3), zone: x[0]")

# ── Ne pas marquer les relevés comme repris tant que les données ne sont pas arrivées ──
rep("if (!d.seeded.pro2025) {", "if (!d.seeded.pro2025 && FIN_SEED_PRO_2025) {")
rep("if (!d.seeded.allActive) {", "if (!d.seeded.allActive && d.seeded.pro2025) {")
rep("if (!d.seeded.y2026) {", "if (!d.seeded.y2026 && d.seeded.pro2025 && FIN_SEED_2026) {")

# ── Chargeur ──
rep("  // ── CONNEXION SÉCURISÉE FIREBASE (Authentication) ─", r"""  // ── DONNÉES PRIVÉES (22/12/2026) ─────────────────────────────────────────────────────────────
  // Paiements Stripe, Verified Trainer, relevés bancaires et conversation « Mon Histoire » ne sont PLUS dans cette page
  // ni dans des fichiers à côté : la page est publique, tout le monde pouvait les lire dans son code source.
  // Ils sont dans la zone privée de la base (connexion sécurisée obligatoire), un texte JSON par rubrique.
  // NE JAMAIS remettre de données de clientes ou de comptes dans ce fichier.
  var SFM_PRIVE_PATH = 'superfitmum_private/donnees_v1';
  var sfmPriveP = null;
  window.SFM_PRIVE_OK = false;
  function sfmPriveLoad() {
    if (sfmPriveP) return sfmPriveP;
    sfmPriveP = new Promise(function (resolve, reject) {
      // Rien ne part avant le déverrouillage : la zone privée est fermée tant que la connexion sécurisée n'est pas faite.
      if (!window.__sfmBootDone) { var w = setInterval(function () { if (window.__sfmBootDone) { clearInterval(w); go(); } }, 300); } else go();
      function go() {
      if (!initSyncFirebase()) { reject(new Error('hors ligne')); return; }
      var to = setTimeout(function () { reject(new Error('délai dépassé')); }, 20000);
      dashFbDB.ref(SFM_PRIVE_PATH).once('value').then(function (sn) {
        clearTimeout(to);
        var v = sn.val(); if (!v) { reject(new Error('données absentes')); return; }
        var g = function (k) { return v[k] ? JSON.parse(v[k]) : null; };
        var fin = g('fin') || {};
        FIN_TXT = { livret25: fin.livret25, pension: fin.pension };
        FIN_TX26 = fin.tx26 || []; FIN_SEED_PRO_2025 = fin.pro25 || null; FIN_SEED_2026 = fin.a26 || null;
        ASSO_STRIPE_PIL = g('pil') || [];
        window.HIST_CONV = g('hist') || [];
        window.SFM_STRIPE = window.SFM_STRIPE || g('stripe') || undefined;
        window.SFM_VT = g('vt') || undefined;
        SFMB_DEFAULT_CLIENTS = (g('fact') || []).map(function (c, i) { c.id = 'init_' + i; return c; });
        try { if (!localStorage.getItem('sfm_facturation_data') && !(sfmBillingData && sfmBillingData.length)) sfmBillingData = null; } catch (e) {}
        window.SFM_PRIVE_OK = true;
        setTimeout(function () { try { finRefreshAll(); } catch (e) {} }, 0);
        resolve(true);
      }).catch(function (e) { clearTimeout(to); reject(e); });
      }
    });
    sfmPriveP.catch(function (e) { console.warn('Données privées non chargées :', (e && (e.code || e.message)) || e); setTimeout(function () { sfmPriveP = null; }, 3000); });
    return sfmPriveP;
  }
  window.sfmPriveLoad = sfmPriveLoad;

  // ── CONNEXION SÉCURISÉE FIREBASE (Authentication) ─""")
rep("    initDashboardAccessControl();\n    setTimeout(function() { try { cfSyncAll();", "    initDashboardAccessControl();\n    try { sfmPriveLoad(); } catch (e) {}\n    setTimeout(function() { try { cfSyncAll();")

# ── Stripe ──
rep("""  if(loadErr){cb();return;}
  if(STR_Q)""", """  if(STR_Q)""")
m = re.search(r"  var s=document\.createElement\('script'\);s\.src='asso_stripe_data\.js\?v=\d+';\n  s\.onload=.*?\n  s\.onerror=.*?\n  document\.head\.appendChild\(s\);\n", t)
t = t[:m.start()] + """  window.sfmPriveLoad().then(function(){if(window.SFM_STRIPE){loadErr='';prep();liveMerge(done);}else{loadErr='vide';done();}},function(){loadErr='absent';done();});
""" + t[m.end():]
rep("""'<div class="fa-empty">Le fichier <b>asso_stripe_data.js</b> est introuvable. Ajoute-le au même endroit que le tableau de bord (GitHub), puis recharge la page.</div>'""",
    """'<div class="fa-empty">Les paiements Stripe n’ont pas pu être chargés depuis ta zone privée. Vérifie ta connexion internet, puis recharge la page.</div>'""")
rep("""'Fichier <b>asso_stripe_data.js</b> introuvable (à publier à côté du tableau de bord).'""", """'Paiements Stripe non chargés : vérifie ta connexion, puis recharge la page.'""")

# ── Verified Trainer ──
rep("var VT_AT='2026-11-25',", "var VT_AT='',")
m = re.search(r"  if\(window\.SFM_VT\)\{done\(\);return;\}\n  var sc=.*?\n", t)
t = t[:m.start()] + "  if(window.SFM_VT){done();return;}\n  window.sfmPriveLoad().then(done,function(){});\n" + t[m.end():]
rep("  var el=$('faVtRemind');if(!el)return;\n", "  var el=$('faVtRemind');if(!el||!VT_LOADED)return;\n")
rep("📤 À publier : mise à jour Verified Trainer du 15", "📤 À importer : mise à jour Verified Trainer du 15")
rep("Publie le fichier <b>vt_data.js</b> sur GitHub, au même endroit que <b>tableau_superfitmum.html</b>.<br>", "Choisis le fichier <b>vt_data.js</b> ci-dessous : il est rangé dans ta zone privée. <b>Ne le mets plus sur GitHub</b>, il contient des données de clientes.<br>")
m = re.search(r"<button onclick=\"faVtRemindDone\(\)\"[^>]*>✅ C’est publié</button>", t)
t = t[:m.start()] + """<label style="display:inline-block;padding:8px 16px;border-radius:20px;background:#3F5D46;color:#fff;font-weight:700;font-size:13px;cursor:pointer">📥 Importer vt_data.js<input type="file" accept=".js,.json" style="display:none" onchange="faVtImportFile(this)"></label>""" + t[m.end():]
rep("window.faVtRemindDone=function(){", """// Importe le fichier vt_data.js du mois directement dans la zone privée de la base (plus de passage par GitHub).
window.faVtImportFile=function(inp){
  var f=inp&&inp.files&&inp.files[0];if(!f)return;
  var r=new FileReader();
  r.onload=function(){
    var d=null;try{var s=String(r.result);d=JSON.parse(s.slice(s.indexOf('{'),s.lastIndexOf('}')+1));}catch(e){}
    if(!d||!d.at||!Array.isArray(d.rows)||!d.rows.length){alert('Ce fichier n’est pas un relevé Verified Trainer (vt_data.js).');return;}
    var db=null;try{db=initSyncFirebase();}catch(e){}
    if(!db){alert('Pas de connexion internet : réessaie.');return;}
    d.emails=Object.assign({},VT_EM,d.emails||{});
    db.ref('superfitmum_private/donnees_v1/vt').set(JSON.stringify(d)).then(function(){
      window.SFM_VT=d;VT_LOADED=false;window.faVtRemindDone();
      vtLoad(function(){vtAutoApply();vtRemind();try{renderV();}catch(e){}});
      try{showToast('✅ Verified Trainer mis à jour');}catch(e){}
    }).catch(function(e){alert('L’enregistrement n’a pas marché ('+((e&&(e.code||e.message))||'erreur')+'). Rien n’a été modifié.');});
  };
  r.readAsText(f);
};
window.faVtRemindDone=function(){""")

os.makedirs(dst, exist_ok=True)
open(os.path.join(dst, 'tableau_superfitmum.html'), 'w', encoding='utf-8', newline='').write(t)
json.dump({k: J(v) for k, v in P.items()}, open(os.path.join(dst, 'donnees_privees.json'), 'w', encoding='utf-8'), ensure_ascii=False)
print({k: len(J(v)) for k, v in P.items()})
