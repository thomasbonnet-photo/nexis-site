#!/usr/bin/env bash
# Nexis Workshop · la surveillance du site.
# Lancé toutes les heures par GitHub (.github/workflows/surveillance.yml), ou à la main :
#   bash outils/surveiller.sh                         -> le site en ligne
#   bash outils/surveiller.sh http://127.0.0.1:8811   -> un site lancé en local
# Si un contrôle rate, le script s'arrête en erreur (code 1). Arrêté par le test de sécurité d'o2switch : code 3.
set -u
BASE="${1:-https://nexisworkshop.fr}"
LENT=5            # secondes : au-delà, une page est jugée trop lente
CERT_JOURS=14     # le certificat doit encore valoir au moins 14 jours
rates=0
resume="${GITHUB_STEP_SUMMARY:-/dev/null}"
echo "| Contrôle | Résultat | Détail |" >> "$resume"
echo "|---|---|---|" >> "$resume"

note() {  # note <ok|alerte|rate> <contrôle> <détail>
  local signe="✅"; [ "$1" = "alerte" ] && signe="⚠️"; [ "$1" = "rate" ] && signe="❌" && rates=$((rates + 1))
  printf '%s %-30s %s\n' "$signe" "$2" "$3"
  echo "| $2 | $signe | $3 |" >> "$resume"
}

# Le test de sécurité d'o2switch (anti-robots) arrête parfois le robot de GitHub : toutes les pages répondent alors
# « 503 · Test de sécurité / Security check ». Ce n'est pas une panne du site : on le dit, et on s'arrête avec le code 3.
# Le workflow ne prévient que si ça dure (voir .github/workflows/surveillance.yml).
if curl -s -L --max-time 30 "$BASE/" 2>/dev/null | grep -q 'Security check'; then
  note alerte "Test de sécurité d'o2switch" "le robot de GitHub est arrêté par la protection anti-robots de l'hébergeur : le site n'a pas pu être vérifié cette fois"
  echo; echo "Bloqué par le test de sécurité d'o2switch : ce n'est pas une panne du site."
  exit 3
fi

# page <adresse> <nom> <texte attendu>
page() {
  local sortie code temps
  sortie=$(curl -s -L --max-time 30 -o /tmp/nexis-page -w '%{http_code} %{time_total}' "$BASE$1" 2>/dev/null)
  read -r code temps <<< "$sortie"
  if [ "${code:-000}" = "000" ]; then note rate "$2" "injoignable (pas de réponse en 30 s)"; return; fi
  if [ "$code" != "200" ]; then note rate "$2" "HTTP $code"; return; fi
  if [ -n "$3" ] && ! grep -q "$3" /tmp/nexis-page; then note rate "$2" "page vide ou incomplète (« $3 » introuvable)"; return; fi
  if awk "BEGIN{exit !($temps > $LENT)}"; then note alerte "$2" "lente : ${temps} s"; return; fi
  note ok "$2" "${temps} s"
}

page "/"                  "Accueil"            "Nexis"
page "/programme/"        "Programme"          "programme"
page "/formateurs/"       "Formateurs"         "Marine"
page "/lieu/"             "Le lieu"            "Saint-Lambert"
page "/tarifs/"           "Tarifs"             "financement"
page "/faq/"              "Questions"          "Questions"
page "/contact/"          "Contact"            "lead_forms"
page "/mentions-legales/" "Mentions légales"   "o2switch"

# Une photo s'affiche
sortie=$(curl -sS --max-time 30 -o /dev/null -w '%{http_code} %{content_type} %{size_download}' "$BASE/img/maries-voile-etreinte-800.webp" 2>&1)
read -r code type taille <<< "$sortie"
if [ "$code" = "200" ] && [ "${type#image/}" != "$type" ] && [ "${taille:-0}" -gt 1000 ]; then note ok "Photos" "$((taille / 1024)) ko"; else note rate "Photos" "$sortie"; fi

# Les liens vers l'extérieur : prise de rendez-vous et formulaire Fotostudio
lien() {  # lien <adresse> <nom>
  local code
  code=$(curl -s -L --max-time 30 -o /dev/null -w '%{http_code}' -A 'Mozilla/5.0 (surveillance Nexis)' "$1" 2>/dev/null)
  case "$code" in 2*|3*) note ok "$2" "HTTP $code" ;; 429) note alerte "$2" "HTTP 429 (trop de visites, à revoir plus tard)" ;; *) note rate "$2" "HTTP $code" ;; esac
}
lien "https://calendar.app.google/3ieV8ohYakMApDjv9" "Prise de rendez-vous"
lien "https://www.fotostudio.io/lead_forms/16118"   "Formulaire Fotostudio"

# Le site en ligne seulement : redirection vers https et certificat
if [ "${BASE#https://}" != "$BASE" ]; then
  hote="${BASE#https://}"; hote="${hote%%/*}"
  code=$(curl -sS --max-time 30 -o /dev/null -w '%{http_code} %{redirect_url}' "http://$hote/" 2>&1)
  case "$code" in 301\ https://*) note ok "Redirection https" "$code" ;; *) note rate "Redirection https" "$code" ;; esac
  fin=$(echo | openssl s_client -servername "$hote" -connect "$hote:443" 2>/dev/null | openssl x509 -noout -enddate 2>/dev/null | cut -d= -f2)
  if [ -z "$fin" ]; then note rate "Certificat" "illisible"
  else
    jours=$(( ( $(date -d "$fin" +%s) - $(date +%s) ) / 86400 ))
    if [ "$jours" -lt "$CERT_JOURS" ]; then note rate "Certificat" "expire dans $jours jours ($fin)"; else note ok "Certificat" "encore $jours jours"; fi
  fi
fi

echo
if [ "$rates" -gt 0 ]; then echo "$rates contrôle(s) en échec."; exit 1; fi
echo "Tout va bien."
