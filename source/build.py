#!/usr/bin/env python3
"""Nexis Workshop · fabrique le site statique à partir de la maquette.

    python3 source/build.py

Lit   source/maquette/*.dc.html  (les pages exportées du canvas « Nexis · Site »)
      source/images/              (les photos d'origine, nommées)
      source/polices/             (Montserrat et Cormorant, hébergées sur le site)
Écrit site/                       (ce qui part en ligne chez O2switch, via .cpanel.yml)

Aucune dépendance hors Python 3 et Pillow (pip install pillow).
"""
import html, json, re, shutil
from datetime import datetime, date
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
SRC, OUT = ROOT / 'source', ROOT / 'site'

# ---------------------------------------------------------------- réglages
SITE = 'https://nexisworkshop.fr'          # le nom de domaine, sans / final
RDV = 'https://calendar.app.google/3ieV8ohYakMApDjv9'
FORMULAIRE = 'https://www.fotostudio.io/lead_forms/16118'
PROGRAMME_PDF = None                       # ex. '/docs/programme-nexis.pdf' quand le PDF existe
CREDIT_PORTRAITS = 'Aurianne Raucand'      # photographe des portraits de Marine et Thomas
EDITEUR = {
    'societe': 'SARL Thomas Bonnet Photographe',
    'siren': '888 368 065',
    'adresse': '25 rue Lenepveu, 49100 Angers',
    'email': '',                           # e-mail de contact à ajouter
    'directeur': 'Thomas Bonnet',
}
AUJOURDHUI = date.today().isoformat()
GOOGLE_VERIF = 'google3c4f1f964d3d877a.html'   # fichier de validation Google Search Console : ne pas supprimer

PAGES = [  # fichier maquette, adresse, titre Google, description Google
    ('Accueil', '/', 'Formation photographe de mariage · Nexis Workshop',
     'Trois jours pour trouver ton regard de photographe de mariage, avec Marine Mérieau et Thomas Bonnet. 22–25 mars 2027, près d\'Angers, 10 places.'),
    ('Programme', '/programme/', 'Programme de la formation photographe de mariage · Nexis',
     'Identité, shooting, sélection, communication et tarifs : le détail des trois jours du workshop Nexis, du 23 au 25 mars 2027.'),
    ('Formateurs', '/formateurs/', 'Marine Mérieau et Thomas Bonnet · Formateurs Nexis',
     'Deux photographes de mariage, deux regards différents sur le même métier : qui t\'accompagne pendant les trois jours du workshop.'),
    ('Lieu', '/lieu/', 'Château du Parc Saint-Lambert, près d\'Angers · Nexis',
     'Le workshop Nexis se tient au château du Parc Saint-Lambert, à Saint-Lambert-la-Potherie, aux portes d\'Angers. Accès et déroulé sur place.'),
    ('Tarifs', '/tarifs/', 'Tarifs et financement CPF, OPCO · Formation Nexis',
     '2 100 € TTC en autofinancement, 2 300 € via Formax avec CPF, OPCO ou France Travail. Dossier à déposer au moins un mois avant.'),
    ('Faq', '/faq/', 'Questions fréquentes · Workshop photographe mariage Nexis',
     'Prérequis, financement, déroulé des journées : les réponses aux questions qu\'on nous pose le plus sur le workshop Nexis.'),
    ('Contact', '/contact/', 'Contact et appel découverte · Nexis Workshop',
     'Une question sur le workshop ? Écris-nous, ou réserve un appel découverte avec Marine et Thomas. Réponse sous 48 heures.'),
]
SLUG = {name + '.dc.html': url for name, url, _, _ in PAGES}

# identifiant de l'image dans la maquette -> nom de fichier sur le site
IMAGES = {
    'f784e7e25e33319ee242c9852ece6caa': 'logo-nexis-brun.png', 'ee2d24b0ea7784f33767ebfb605ef382': 'logo-nexis-blanc.png',
    '8a181e9d435b61883447bb24809b2f51': 'grain-papier.png',
    '502c4fe42ecfe4fb22ec71bb335cac50': 'maries-voile-etreinte', 'a8f50f6e64728bdcd8af17da2ea06dbc': 'mariee-grenier-lumiere',
    '86807ca3fdafb36124e7d89c69bc0cbe': 'mariee-fenetre-silhouette', 'ae448d7b043d11b89a9765902886ae5e': 'maries-rire',
    'c7f6696e092691a6ae9c886a02405c82': 'preparatifs-eventails', '59fdbc8cb5b2a8932052ba7b631d1a9a': 'entree-eglise',
    '511bf8f1bf71fd5676a9ecc3360ff26a': 'maries-lumiere-salle', 'd668a97ba9f0f73bd97d1929504ef741': 'preparatifs-cuisine',
    'f379e9f2a8db33090fc1c461249b3ed2': 'baiser-sous-le-voile', '0a86a6bcfd0407dd5e009acd5190847b': 'premiere-danse-coeurs',
    '300d25874824588d4db9250eb376a699': 'soiree-champagne', '96473202dfd694527b3e2be9836eeb80': 'maries-allee-jardin',
    '837c720079a1ebc70115535c535836b0': 'grand-pere-sieste', 'f9d1244728dd0992bc86a5caaf6fae95': 'marie-noeud-papillon',
    '070a8a4f00968e0293408b37bceef247': 'portrait-marine-merieau', 'db9f912a84026f01248b0a7b84302c1c': 'portrait-thomas-bonnet',
    '73facd0cbfa0a4e5f50e5c7c2114a822': 'marine-et-thomas-assis', 'a0e7ae1095d82b39cf87b21703adb407': 'marine-et-thomas-yeux',
    '8a23a6f2b090378246e88a3865d340c3': 'marine-et-thomas-debout', '694802cf6f8363246947aacd2d1f4741': 'marine-et-thomas-appareil',
    '35b25624be6b11548c01971e52dcbe4e': 'mariee-lunettes-coeur', '852842364f5f7e9497cff1d3ff18750e': 'mariee-temoins-eventails',
    'c9687bb51d42e6edb873231b9259f4b5': 'baiser-decapotable', 'c74bc781622ff1682a8f6f275348a6b8': 'sortie-bulles',
    'ab978213dd9803bee307f7cfa8776175': 'baiser-mouvement', '8edaa067c51a58b642ef32dbc8e31226': 'maries-contre-jour',
    'a01c02e263254ea521441d25a73866b5': 'maries-invites-groupe', '798749fffbd043c950566763f0c1981c': 'mariee-temoins-robes-noires',
    '41cd2a60a230b239b5179b3b84c01a9a': 'bouquet-chaussures', '39108119bf5d12db359cedc7f4e97df1': 'enfants-bulles',
    '2781eb3e8d3dbd671e8aaca936d34cf2': 'pyramide-champagne', '9be74baf97e3455201d2f1496a70b5d7': 'chateau-parc-saint-lambert-allee',
    '3013d82f9717522b502fe123f10a2611': 'chateau-parc-saint-lambert-facade', '47a495b9e3a1cdd35865350918a9f168': 'chateau-parc-saint-lambert-salon',
    '8e6580d50428f0128d31ce858ecbbe89': 'chateau-parc-saint-lambert-nuit-maries', '7422a08e49e4d2032fb31dc026893d07': 'chateau-parc-saint-lambert-nuit',
}
HERO_IMAGES = 2  # les premières photos de chaque page se chargent tout de suite, les autres au défilement


# ---------------------------------------------------------------- images
def build_images():
    out = OUT / 'img'
    out.mkdir(parents=True, exist_ok=True)
    dims = {}
    for oid, name in IMAGES.items():
        src = next((SRC / 'images').glob(name.split('.')[0] + '.*'))
        if name.endswith('.png'):
            shutil.copy(src, out / name)
            continue
        im = Image.open(src).convert('RGB')
        w, h = im.size
        if w > 1600:
            im = im.resize((1600, round(h * 1600 / w)), Image.LANCZOS)
        im.save(out / f'{name}.webp', 'WEBP', quality=80, method=6)
        small = im.resize((800, round(im.size[1] * 800 / im.size[0])), Image.LANCZOS) if im.size[0] > 800 else im
        small.save(out / f'{name}-800.webp', 'WEBP', quality=78, method=6)
        dims[oid] = im.size
    # favicon et image de partage
    logo = Image.open(SRC / 'images' / 'logo-nexis-brun.png').convert('RGBA')
    n = logo.crop((0, 0, logo.size[1] + 8, logo.size[1]))  # le N du logo
    for size, fname in [(64, 'favicon.png'), (180, 'apple-touch-icon.png')]:
        bg = Image.new('RGBA', (size, size), (242, 236, 228, 255))
        m = n.copy(); m.thumbnail((int(size * .7), int(size * .7)), Image.LANCZOS)
        bg.alpha_composite(m, ((size - m.size[0]) // 2, (size - m.size[1]) // 2))
        bg.convert('RGB').save(OUT / fname)
    og = Image.open(next((SRC / 'images').glob('chateau-parc-saint-lambert-facade.*'))).convert('RGB')
    w, h = og.size
    og = og.crop((0, int(h * .30), w, int(h * .30) + int(w * 630 / 1200))).resize((1200, 630), Image.LANCZOS)
    shade = Image.new('RGBA', og.size, (40, 32, 26, 0))
    for y in range(630):
        a = int(170 * max(0, (y - 260) / 370))
        shade.paste((40, 32, 26, a), (0, y, 1200, y + 1))
    og = Image.alpha_composite(og.convert('RGBA'), shade)
    blanc = Image.open(SRC / 'images' / 'logo-nexis-blanc.png').convert('RGBA')
    blanc.thumbnail((360, 90), Image.LANCZOS)
    og.alpha_composite(blanc, (60, 630 - blanc.size[1] - 60))
    og.convert('RGB').save(OUT / 'img' / 'partage-nexis.jpg', quality=84)
    return dims


# ---------------------------------------------------------------- styles communs
FONTS = [('Montserrat', w, 'normal', f'montserrat-latin-{w}-normal') for w in (200, 300, 400, 500, 600, 700)] + \
        [('Montserrat', 300, 'italic', 'montserrat-latin-300-italic'),
         ('Cormorant Garamond', 300, 'italic', 'cormorant-garamond-latin-300-italic'),
         ('Cormorant Garamond', 400, 'italic', 'cormorant-garamond-latin-400-italic')]

CSS = '''/* Nexis Workshop · styles communs (fabriqué par source/build.py) */
%(fonts)s
*,*::before,*::after{box-sizing:border-box}
html{-webkit-text-size-adjust:100%%;scroll-behavior:smooth}
html,body{overflow-x:hidden;overflow-x:clip}
body{margin:0;background:#F2ECE4}
img{display:block;max-width:100%%;height:auto}
a{color:#4A3D33}a:hover{color:#5F6E57}
:focus-visible{outline:2px solid #5F6E57;outline-offset:3px}
.pp{background-image:url(/img/grain-papier.png)}
.pr{transition:transform .35s ease,box-shadow .35s ease}
.pr:hover{transform:rotate(0deg) scale(1.04)!important;z-index:20!important}
.tp::before{content:"";position:absolute;top:-12px;left:50%%;width:84px;height:24px;margin-left:-42px;background:rgba(95,110,87,.5);transform:rotate(-4deg)}
.zm{overflow:hidden}.zm img{transition:transform .9s ease}.zm:hover img{transform:scale(1.05)}
.bt{transition:background-color .25s ease,color .25s ease}.bt:hover{background-color:#5F6E57!important;border-color:#5F6E57!important;color:#FFFFFF!important}
summary{list-style:none;cursor:pointer}summary::-webkit-details-marker{display:none}details[open] .pl{transform:rotate(45deg)}.pl{transition:transform .25s ease}
.evitement{position:absolute;left:-9999px;top:0;z-index:99;background:#5b4f47;color:#fff;padding:12px 18px;border-radius:0 0 12px 0}
.evitement:focus{left:0}
.mb{display:none;align-items:center;gap:8px;min-height:44px;padding:0 16px;border-radius:999px;border:1px solid #4A3D33;background:transparent;color:#4A3D33;font:500 12px Montserrat,system-ui,sans-serif;letter-spacing:.04em;cursor:pointer}
.mb i{display:block;width:16px;height:1.5px;background:currentColor;box-shadow:0 -5px 0 currentColor,0 5px 0 currentColor}
.ff{width:100%%;min-height:640px;border:0;border-radius:16px;background:#fff;margin-top:18px}
.legal h2{font-weight:600;font-size:clamp(22px,2.4vw,28px);letter-spacing:-.02em;margin:44px 0 10px}
.legal p,.legal li{max-width:720px}
@media(max-width:820px){
.nv{display:none!important}
.g2{grid-template-columns:minmax(0,1fr)!important}
.g3{grid-template-columns:minmax(0,1fr)!important}
.g4{grid-template-columns:repeat(2,minmax(0,1fr))!important}
.tb{height:150vw!important}
.st{flex-wrap:wrap!important;aspect-ratio:auto!important}.st>figure{flex:1 1 calc(50%% - 3px)!important;aspect-ratio:4/5!important}
.it{grid-template-columns:64px minmax(0,1fr)!important}.it>.dy{display:none!important}
.hv{padding:0 0 40px!important}
.rv{order:-1!important}
.mb{display:inline-flex}
header.ouvert .nv{display:flex!important;order:9;flex-direction:column;align-items:flex-start;gap:18px!important;width:100%%;margin:6px 0 4px!important;padding:18px 0 4px;border-top:1px solid rgba(74,61,51,.18);font-size:15px!important}
.ff{min-height:720px}
}
@media(max-width:420px){header>a.bt{display:none!important}}
@media(prefers-reduced-motion:reduce){*,*::before,*::after{transition:none!important;animation:none!important;scroll-behavior:auto!important}}
'''


def css():
    faces = '\n'.join(
        "@font-face{font-family:'%s';font-style:%s;font-weight:%d;font-display:swap;src:url(/polices/%s.woff2) format('woff2')}"
        % (fam, style, w, f) for fam, w, style, f in FONTS)
    return CSS % {'fonts': faces}


JS = '''<script>
document.querySelectorAll('.mb').forEach(function(b){b.addEventListener('click',function(){
var h=b.closest('header'),o=h.classList.toggle('ouvert');b.setAttribute('aria-expanded',o?'true':'false');});});
</script>'''


# ---------------------------------------------------------------- en-tête de page
def head(title, desc, url, extra=''):
    full = SITE + url
    return f'''<!doctype html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(title)}</title>
<meta name="description" content="{html.escape(desc)}">
<link rel="canonical" href="{full}">
<meta name="theme-color" content="#F2ECE4">
<meta property="og:type" content="website">
<meta property="og:locale" content="fr_FR">
<meta property="og:site_name" content="Nexis Workshop">
<meta property="og:title" content="{html.escape(title)}">
<meta property="og:description" content="{html.escape(desc)}">
<meta property="og:url" content="{full}">
<meta property="og:image" content="{SITE}/img/partage-nexis.jpg">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" type="image/png" href="/favicon.png">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<link rel="preload" href="/polices/montserrat-latin-300-normal.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="/polices/montserrat-latin-600-normal.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="/site.css?v={AUJOURDHUI}">
{extra}</head>
<body>
<a class="evitement" href="#contenu">Aller au contenu</a>
'''


def jsonld():
    data = [{
        '@context': 'https://schema.org', '@type': 'EducationEvent',
        'name': 'Nexis Workshop · formation photographe de mariage',
        'description': 'Workshop de trois jours pour photographes de mariage en activité : identité, shooting, sélection, communication et tarifs. 10 places.',
        'startDate': '2027-03-22', 'endDate': '2027-03-25',
        'eventStatus': 'https://schema.org/EventScheduled',
        'eventAttendanceMode': 'https://schema.org/OfflineEventAttendanceMode',
        'maximumAttendeeCapacity': 10,
        'image': [SITE + '/img/partage-nexis.jpg'],
        'location': {'@type': 'Place', 'name': 'Château du Parc Saint-Lambert',
                     'address': {'@type': 'PostalAddress', 'streetAddress': 'Lieu-dit La Chaussée',
                                 'addressLocality': 'Saint-Lambert-la-Potherie', 'postalCode': '49070', 'addressCountry': 'FR'}},
        'offers': [
            {'@type': 'Offer', 'name': 'Autofinancement', 'price': '2100', 'priceCurrency': 'EUR',
             'availability': 'https://schema.org/LimitedAvailability', 'validFrom': '2026-12-15', 'url': SITE + '/tarifs/'},
            {'@type': 'Offer', 'name': 'Financement via Formax (CPF, OPCO, France Travail)', 'price': '2300', 'priceCurrency': 'EUR',
             'availability': 'https://schema.org/LimitedAvailability', 'validFrom': '2026-12-15', 'url': SITE + '/tarifs/'}],
        'organizer': {'@type': 'Organization', 'name': 'Nexis Workshop', 'url': SITE,
                      'sameAs': ['https://www.instagram.com/nexisworkshop/']},
        'performer': [{'@type': 'Person', 'name': 'Marine Mérieau', 'sameAs': ['https://www.instagram.com/marinemerieauphotographe/']},
                      {'@type': 'Person', 'name': 'Thomas Bonnet', 'url': 'https://thomasbonnet.com',
                       'sameAs': ['https://www.instagram.com/thomas_bonnet_photographe/']}],
    }]
    return '<script type="application/ld+json">\n' + json.dumps(data[0], ensure_ascii=False, indent=1) + '\n</script>\n'


# ---------------------------------------------------------------- transformation d'une page de la maquette
def transform(raw, dims, is_contact=False):
    body = raw[raw.index('</helmet>') + 9: raw.index('</x-dc>')].strip()

    # 1. liens entre pages
    for f, url in SLUG.items():
        body = body.replace(f'href="{f}"', f'href="{url}"')

    # 2. le bouton PDF du programme, tant que le PDF n'existe pas
    if PROGRAMME_PDF:
        body = body.replace('href="#pdf"', f'href="{PROGRAMME_PDF}" target="_blank" rel="noopener"')
    else:
        body = re.sub(r'<a class="bt" href="#pdf"[^>]*>.*?</a>', '', body)

    # 2 bis. le bandeau « Ils nous accompagnent » attend les logos des partenaires : caché d'ici là
    body = re.sub(r'\s*<!-- PARTENAIRES[^>]*-->\s*<div class="pp"[^>]*>\s*<div[^>]*>\s*<div[^>]*>Ils nous accompagnent</div>.*?</div>\s*</div>\s*</div>',
                  '', body, count=1, flags=re.S)
    assert 'Logo partenaire' not in body, 'bandeau partenaires vide resté en place'

    # 3. le formulaire de contact : celui de Fotostudio
    if is_contact:
        body = re.sub(r'<form\b.*?</form>',
                      f'<iframe class="ff" src="{FORMULAIRE}" title="Formulaire de contact Nexis" loading="lazy"></iframe>',
                      body, flags=re.S)

    # 4. l'en-tête : logo cliquable et bouton Menu sur téléphone
    def fix_header(m):
        h = m.group(0)
        h = re.sub(r'^(<header\b[^>]*>)\s*(<img [^>]*alt="Nexis"[^>]*>)',
                   r'\1<a href="/" aria-label="Nexis, retour à l\'accueil" style="display:block">\2</a>', h)
        h = h.replace('<nav class="nv"', '<button class="mb" type="button" aria-expanded="false" aria-controls="menu"><i></i>Menu</button>\n<nav id="menu" class="nv"', 1)
        return h
    body = re.sub(r'<header\b.*?</header>', fix_header, body, count=1, flags=re.S)

    # 5. images : WebP, deux tailles, chargement différé
    n = [0]

    def fix_img(m):
        tag, oid = m.group(0), m.group(1)
        name = IMAGES[oid]
        if name.endswith('.png'):
            return tag.replace(f'/_blob/{oid}', f'/img/{name}')
        n[0] += 1
        w, h = dims[oid]
        new = tag.replace(f'src="/_blob/{oid}"',
                          f'src="/img/{name}.webp" srcset="/img/{name}-800.webp 800w, /img/{name}.webp {w}w" '
                          f'sizes="(max-width: 820px) 100vw, 50vw" width="{w}" height="{h}"')
        if n[0] > HERO_IMAGES:
            new = new.replace('<img ', '<img loading="lazy" decoding="async" ', 1)
        else:
            new = new.replace('<img ', '<img fetchpriority="high" ', 1) if n[0] == 1 else new
        return new
    body = re.sub(r'<img\b[^>]*src="/_blob/([0-9a-f]+)"[^>]*>', fix_img, body)
    body = re.sub(r'/_blob/([0-9a-f]+)', lambda m: '/img/' + IMAGES[m.group(1)], body)

    # 6. pied de page : liens légaux vers les bonnes pages, crédits
    body = re.sub(r'(<div )(style="[^"]*">Conditions</div>)', r'\1id="conditions" \2', body, count=1)
    body = re.sub(r'<details([^>]*)>(\s*<summary[^>]*>Accessibilité)', r'<details id="accessibilite"\1>\2', body, count=1)
    body = re.sub(r'href="[^"]*"([^>]*>Conditions générales</a>)', r'href="/tarifs/#conditions"\1', body)
    body = re.sub(r'href="[^"]*"([^>]*>Accessibilité</a>)', r'href="/programme/#accessibilite"\1', body)
    body = re.sub(r'href="[^"]*"([^>]*>Mentions légales</a>)', r'href="/mentions-legales/"\1', body)
    if PROGRAMME_PDF:
        body = re.sub(r'href="[^"]*"([^>]*>Programme \(PDF\)</a>)', f'href="{PROGRAMME_PDF}"\\1', body)
    else:
        body = re.sub(r'<a [^>]*>Programme \(PDF\)</a>', '', body)
    body = re.sub(r'<span>© 20\d\d Nexis Workshop</span>',
                  '<span>© 2026 Nexis Workshop · <a href="/mentions-legales/" style="color:inherit">Mentions légales</a> · '
                  '<a href="/confidentialite/" style="color:inherit">Confidentialité</a></span>', body)
    body = re.sub(r'(Orianne|Aurianne) Raucand', CREDIT_PORTRAITS, body)

    # 7. ancre de contenu pour l'accès clavier : juste après l'en-tête
    body = body.replace('</header>', '</header>\n<div id="contenu"></div>', 1)
    assert '/_blob/' not in body and '.dc.html' not in body, 'lien de maquette oublié'
    return body


def page_html(title, desc, url, body, extra=''):
    return head(title, desc, url, extra) + body + '\n' + JS + '\n</body>\n</html>\n'


# ---------------------------------------------------------------- pages légales et 404
def shell(accueil_body):
    """L'en-tête et le pied de page de l'accueil, pour habiller les pages simples."""
    hdr = re.search(r'<header\b.*?</header>', accueil_body, re.S).group(0)
    ftr = re.search(r'<footer\b.*?</footer>', accueil_body, re.S).group(0)
    top = ('<div style="color:#4A3D33;font-family:Montserrat,system-ui,sans-serif;font-weight:300;font-size:15px;line-height:1.7">'
           '<div class="pp" style="background-color:#F2ECE4"><div style="max-width:1380px;margin:0 auto;padding:0 clamp(20px,4vw,56px)">'
           + hdr + '</div></div>')
    return top, ftr + '</div>'


def simple_page(top, bottom, kicker, title, content):
    return (top + '<div id="contenu"></div><main class="pp legal" style="background-color:#F2ECE4"><div style="max-width:1380px;margin:0 auto;'
            'padding:40px clamp(20px,4vw,56px) 110px"><div style="font-size:10.5px;font-weight:600;letter-spacing:.22em;'
            f'text-transform:uppercase;color:#5F6E57">{kicker}</div><h1 style="margin:18px 0 10px;font-weight:600;'
            f'font-size:clamp(32px,3.6vw,50px);line-height:1.05;letter-spacing:-.03em;text-transform:uppercase">{title}</h1>'
            + content + '</div></main>' + bottom)


def legal_pages(top, bottom):
    e = EDITEUR
    contact = (f'<a href="mailto:{e["email"]}">{e["email"]}</a> ou ' if e['email'] else '') + 'le <a href="/contact/">formulaire de contact</a>'
    mentions = f'''
<h2>L'éditeur du site</h2>
<p>{e["societe"]}, SARL immatriculée sous le numéro SIREN {e["siren"]}, siège : {e["adresse"]}.<br>
Contact : {contact}.<br>Directeur de la publication : {e["directeur"]}.</p>
<p>La formation Nexis est portée par Formax, organisme de formation partenaire.</p>
<h2>L'hébergeur</h2>
<p>o2switch, Chemin des Pardiaux, 63000 Clermont-Ferrand, France · <a href="https://www.o2switch.fr" rel="noopener">o2switch.fr</a> · 04 44 44 60 40.</p>
<h2>Les photos et les textes</h2>
<p>Les photos de mariage sont de Marine Mérieau et de Thomas Bonnet, les portraits de Marine et Thomas de {CREDIT_PORTRAITS}. Elles ne peuvent pas être reprises sans l'accord de leur auteur. Tu te reconnais sur une photo et tu préfères qu'elle disparaisse ? Écris-nous : on la retire.</p>
'''
    confid = f'''
<h2>Ce que le site ne fait pas</h2>
<p>Le site ne mesure pas ton passage : pas de statistiques, pas de publicité, pas de pistage, aucun cookie déposé par le site lui-même. Les polices de caractères sont hébergées sur le site.</p>
<h2>Le formulaire de contact</h2>
<p>Le formulaire de la page Contact est fourni par Fotostudio, le logiciel de gestion de {e["societe"]}. Ce que tu y écris (prénom, nom, e-mail, message) sert uniquement à te répondre et à suivre ta demande. Ces informations sont gardées trois ans après notre dernier échange, puis effacées. Fotostudio peut déposer les cookies nécessaires au fonctionnement de son formulaire.</p>
<h2>La prise de rendez-vous</h2>
<p>Les boutons « Réserver un appel » ouvrent l'agenda de réservation de Google. Les informations que tu y donnes sont traitées par Google pour créer le rendez-vous.</p>
<h2>Tes droits</h2>
<p>Tu peux demander à voir, corriger ou effacer les informations te concernant, en écrivant via {contact}. Si notre réponse ne te convient pas, tu peux saisir la CNIL (<a href="https://www.cnil.fr" rel="noopener">cnil.fr</a>).</p>
<p>Responsable du traitement : {e["societe"]}, {e["adresse"]}.</p>
'''
    p404 = '''<p style="max-width:520px;font-size:16px">Cette page n'existe pas, ou plus. Le workshop, lui, est bien là.</p>
<div style="display:flex;flex-wrap:wrap;gap:10px;margin-top:28px"><a class="bt" href="/" style="display:inline-flex;align-items:center;min-height:46px;padding:0 24px;border-radius:999px;background:#5b4f47;color:#FFFFFF;text-decoration:none;font-size:12.5px;font-weight:500;letter-spacing:.03em">Retour à l'accueil</a>
<a class="bt" href="/programme/" style="display:inline-flex;align-items:center;min-height:46px;padding:0 24px;border-radius:999px;border:1px solid #4A3D33;color:#4A3D33;text-decoration:none;font-size:12.5px;font-weight:500;letter-spacing:.03em">Voir le programme</a></div>'''
    robots_no = '<meta name="robots" content="noindex">\n'
    return [
        ('/mentions-legales/', 'Mentions légales · Nexis Workshop', 'Éditeur, hébergeur et crédits du site Nexis Workshop.',
         simple_page(top, bottom, 'Le cadre', 'Mentions légales', mentions), robots_no),
        ('/confidentialite/', 'Confidentialité · Nexis Workshop', 'Ce que le site Nexis Workshop fait, et ne fait pas, de tes données.',
         simple_page(top, bottom, 'Tes données', 'Confidentialité', confid), robots_no),
        ('/404.html', 'Page introuvable · Nexis Workshop', 'Cette page n\'existe pas.',
         simple_page(top, bottom, 'Erreur 404', 'Page introuvable', p404), robots_no),
    ]


# ---------------------------------------------------------------- fichiers du serveur
HTACCESS = '''# Nexis Workshop · réglages du serveur (o2switch) · fabriqué par source/build.py
Options -Indexes
DirectoryIndex index.html
ErrorDocument 404 /404.html
AddDefaultCharset UTF-8
AddType image/webp .webp
AddType font/woff2 .woff2

RewriteEngine On
# Toujours en https, sur l'adresse principale seule (pas de www, pas d'adresse technique o2switch)
# Le certificat se renouvelle via /.well-known, qui reste accessible.
RewriteCond %%{REQUEST_URI} !^/\\.well-known/
RewriteCond %%{HTTPS} off [OR]
RewriteCond %%{HTTP_HOST} !^%(host_re)s$ [NC]
RewriteRule ^ %(site)s%%{REQUEST_URI} [L,R=301]

<IfModule mod_deflate.c>
  AddOutputFilterByType DEFLATE text/html text/css application/javascript image/svg+xml application/xml text/plain
</IfModule>
<IfModule mod_expires.c>
  ExpiresActive On
  ExpiresByType image/webp "access plus 1 year"
  ExpiresByType image/jpeg "access plus 1 year"
  ExpiresByType image/png "access plus 1 month"
  ExpiresByType font/woff2 "access plus 1 year"
  ExpiresByType text/css "access plus 1 week"
  ExpiresByType text/html "access plus 0 seconds"
</IfModule>
<IfModule mod_headers.c>
  Header always set X-Content-Type-Options "nosniff"
  Header always set Referrer-Policy "strict-origin-when-cross-origin"
  Header always set X-Frame-Options "SAMEORIGIN"
  Header always set Permissions-Policy "camera=(), microphone=(), geolocation=()"
</IfModule>
'''


def main():
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir()
    dims = build_images()
    shutil.copytree(SRC / 'polices', OUT / 'polices')
    (OUT / 'site.css').write_text(css())

    bodies = {}
    for name, url, title, desc in PAGES:
        raw = (SRC / 'maquette' / f'{name}.dc.html').read_text()
        body = transform(raw, dims, is_contact=(name == 'Contact'))
        bodies[name] = body
        extra = jsonld() if url == '/' else ''
        dest = OUT / url.strip('/') / 'index.html' if url != '/' else OUT / 'index.html'
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(page_html(title, desc, url, body, extra))

    top, bottom = shell(bodies['Accueil'])
    for url, title, desc, body, extra in legal_pages(top, bottom):
        dest = OUT / '404.html' if url == '/404.html' else OUT / url.strip('/') / 'index.html'
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(page_html(title, desc, url, body, extra))

    (OUT / 'version.txt').write_text(datetime.now().strftime('%Y-%m-%d %H:%M') + '\n')   # date de la version en ligne
    (OUT / GOOGLE_VERIF).write_text(f'google-site-verification: {GOOGLE_VERIF}')
    (OUT / 'robots.txt').write_text(f'User-agent: *\nAllow: /\n\nSitemap: {SITE}/sitemap.xml\n')
    urls = ''.join(f'  <url><loc>{SITE}{u}</loc><lastmod>{AUJOURDHUI}</lastmod></url>\n' for _, u, _, _ in PAGES)
    (OUT / 'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?>\n'
                                     '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + urls + '</urlset>\n')
    (OUT / '.htaccess').write_text(HTACCESS % {'site': SITE, 'host_re': SITE.split('//')[1].replace('.', '\\.')})
    total = sum(f.stat().st_size for f in OUT.rglob('*') if f.is_file())
    print(f'site/ fabriqué : {len(PAGES) + 3} pages, {total / 1e6:.1f} Mo')


if __name__ == '__main__':
    main()
