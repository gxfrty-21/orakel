#!/usr/bin/env bash
# Legt eine Always-Free-VM (A1, 2 OCPU / 12 GB) in der Oracle Cloud Shell oder
# mit der OCI-Kommandozeile auf dem eigenen PC an und versucht es bei fehlender
# Kapazität alle 2-5 Minuten erneut.
#
# Aufruf in der Oracle Cloud Shell (Browser-Konsole von Oracle), am besten in
# tmux, damit das Skript bei einem Verbindungsabbruch weiterläuft:
#   tmux new -s orakel
#   SSH_PUB_DATEI=~/orakel-ssh.pub bash ~/oracle-vm-retry.sh
# Nach dem Wiederverbinden: tmux attach
#
# Alternativ lokal auf dem Windows-PC in Git Bash mit der OCI-Kommandozeile
# (oci) und eingerichtetem API-Schlüssel (~/.oci/config), ohne
# Cloud-Shell-Zeitlimit; Schritte in docs/spider/ORACLE-MIGRATION.md,
# Abschnitt 1.1:
#   SSH_PUB_DATEI=~/ssh-key-2026-12-26.pub bash scripts/oracle-vm-retry.sh
#
# Einstellungen (Umgebungsvariablen, alle optional):
#   SSH_PUB_DATEI       Pfad zur öffentlichen Schlüsseldatei (.pub).
#                       Standard: ~/orakel-ssh.pub. Der private Schlüssel
#                       bleibt auf dem eigenen Rechner und wird hier nie
#                       gebraucht.
#   REGION              Region, Standard: eu-zurich-1
#   COMPARTMENT_NAME    Root-Compartment, Standard: gxfrty21
#   COMPARTMENT_ID      OCID statt Name (optional)
#   AD_NAME             Availability Domain, Standard: fAcb:EU-ZURICH-1-AD-1
#   WARTE_MIN_SEKUNDEN / WARTE_MAX_SEKUNDEN
#                       Wartezeit zwischen Versuchen, Standard 120 und 300.
#   STATUS_WARTE_SEKUNDEN / STATUS_VERSUCHE
#                       Wartezeit und Versuche beim Warten auf AVAILABLE,
#                       Standard: 2 Sekunden und 150 (5 Minuten).
#
# Das Skript legt nur Always-Free-taugliche Ressourcen an: A1 mit 2 OCPU und
# 12 GB, 50 GB Boot-Volume, 1 öffentliche IPv4, vorhandenes, unvollständiges
# oder neues VCN mit Internet-Gateway, Routentabelle und öffentlichem Subnetz
# 10.0.0.0/24.
# Es richtet nichts auf der VM ein, ändert keine Kostenstufe und keinen Code
# oder Konfiguration von orakel. Bei Kapazitätsmangel ("Out of host capacity"
# oder "Out of capacity") versucht es weiter; bei anderen Fehlern gibt es die
# Meldung vollständig aus und stoppt.
set -euo pipefail
export LC_ALL=C
umask 077

SSH_PUB_DATEI="${SSH_PUB_DATEI:-${HOME:-}/orakel-ssh.pub}"
REGION="${REGION:-eu-zurich-1}"
COMPARTMENT_NAME="${COMPARTMENT_NAME:-gxfrty21}"
COMPARTMENT_ID="${COMPARTMENT_ID:-}"
AD_NAME="${AD_NAME:-fAcb:EU-ZURICH-1-AD-1}"
WARTE_MIN="${WARTE_MIN_SEKUNDEN:-120}"
WARTE_MAX="${WARTE_MAX_SEKUNDEN:-300}"
STATUS_WARTE_SEKUNDEN="${STATUS_WARTE_SEKUNDEN:-2}"
STATUS_VERSUCHE="${STATUS_VERSUCHE:-150}"

INSTANZ_NAME="Orakel Trading Bot"
SHAPE="VM.Standard.A1.Flex"
IMAGE_OS="Canonical Ubuntu"
IMAGE_MUSTER="Ubuntu-24.04-Minimal-aarch64"
SUBNET_CIDR="10.0.0.0/24"
VCN_CIDR="10.0.0.0/16"
NETZ_VCN_NAME="orakel-vcn"
NETZ_IGW_NAME="orakel-igw"
NETZ_RT_NAME="orakel-rt"
NETZ_SUBNET_NAME="orakel-subnet"
TMP=""
TMP_OCI=""

aufraeumen() {
  if [ -n "${TMP:-}" ]; then
    rm -rf "$TMP"
  fi
}
trap aufraeumen EXIT

fehler() { echo "FEHLER: $*" >&2; exit 1; }
info()   { echo "==> $*"; }
datum_utc() { date -u '+%Y-%m-%d %H:%M:%S UTC'; }

oci_() {
  # Einheitliche Region für alle Aufrufe; --region ist ein globaler Parameter.
  oci "$@" --region "$REGION"
}

ocid_pruefen() {
  # $1 = erwarteter OCID-Typ, $2 = OCID, $3 = Bezeichnung für die Meldung
  case "$2" in
    ocid1."$1".*) ;;
    *) fehler "$3: unerwartete Kennung '${2:-leer}'." ;;
  esac
}

ipv4_gueltig() {
  [[ "${1:-}" =~ ^([0-9]{1,3}\.){3}[0-9]{1,3}$ ]]
}

zufalls_warten() {
  local spanne=$(( WARTE_MAX - WARTE_MIN + 1 ))
  echo $(( WARTE_MIN + RANDOM % spanne ))
}

kapazitaetsfehler() {
  printf '%s\n' "$1" | grep -Eiq \
    'out of (host )?capacity|outof(host)?capacity|insufficient (host )?capacity|no (host )?capacity'
}

nicht_gefunden() {
  printf '%s\n' "${1:-}" | grep -Eiq \
    'NotAuthorizedOrNotFound|Not Found|"status"[[:space:]]*:[[:space:]]*404'
}

lesen() {
  # $1 = Zielvariable, $2 = Bezeichnung, Rest = OCI-Befehl.
  # Eine inzwischen gelöschte Ressource (404) gibt 1 zurück; alle anderen
  # API-Fehler werden ausgegeben und stoppen das Skript. stderr wird nur im
  # Fehlerfall ausgegeben, damit Hinweise bei Erfolg die Ausgabe nicht stören.
  local ziel="$1" bezeichnung="$2" antwort meldung
  shift 2
  if ! antwort="$(oci_ "$@" 2>"$TMP/oci-fehler.txt")"; then
    meldung="$(<"$TMP/oci-fehler.txt")"
    if nicht_gefunden "$meldung$antwort"; then
      return 1
    fi
    [ -z "$meldung" ] || printf '%s\n' "$meldung" >&2
    [ -z "$antwort" ] || printf '%s\n' "$antwort" >&2
    fehler "$bezeichnung konnte nicht gelesen werden (siehe Meldung oben)."
  fi
  printf -v "$ziel" '%s' "$antwort"
}

warten_bis_available() {
  # $1 = Bezeichnung, Rest = OCI-Get-Befehl ohne Query.
  # Wartet bei PROVISIONING bis AVAILABLE (Standard: maximal 5 Minuten); eine
  # inzwischen gelöschte Ressource (404) gibt 1 zurück.
  local bezeichnung="$1" zustand="" versuch
  shift
  for (( versuch = 1; versuch <= STATUS_VERSUCHE; versuch++ )); do
    lesen zustand "$bezeichnung" "$@" \
      --query 'data."lifecycle-state"' --raw-output || return 1
    case "$zustand" in
      AVAILABLE)
        return 0
        ;;
      PROVISIONING)
        if [ "$versuch" -eq 1 ]; then
          info "$bezeichnung ist noch PROVISIONING; warte auf AVAILABLE"
        fi
        sleep "$STATUS_WARTE_SEKUNDEN"
        ;;
      *)
        fehler "$bezeichnung hat einen unerwarteten Zustand: '${zustand:-leer}'."
        ;;
    esac
  done
  fehler "$bezeichnung wurde nicht rechtzeitig AVAILABLE (letzter Zustand: ${zustand:-unbekannt})."
}

# --- Eingaben prüfen, bevor OCI-Ressourcen angelegt werden ---

command -v oci >/dev/null 2>&1 \
  || fehler "Der Befehl oci fehlt. Starte das Skript in der Oracle Cloud Shell (Browser-Konsole); dort ist oci schon eingerichtet. Oder installiere die OCI-Kommandozeile auf deinem PC (siehe docs/spider/ORACLE-MIGRATION.md, Abschnitt 1.1)."

[[ "$WARTE_MIN" =~ ^(0|[1-9][0-9]{0,3})$ ]] \
  || fehler "WARTE_MIN_SEKUNDEN muss eine ganze Zahl von 0 bis 9999 sein."
[[ "$WARTE_MAX" =~ ^(0|[1-9][0-9]{0,3})$ ]] \
  || fehler "WARTE_MAX_SEKUNDEN muss eine ganze Zahl von 0 bis 9999 sein."
[ "$WARTE_MIN" -le "$WARTE_MAX" ] \
  || fehler "WARTE_MIN_SEKUNDEN darf nicht größer als WARTE_MAX_SEKUNDEN sein."
[[ "$STATUS_WARTE_SEKUNDEN" =~ ^(0|[1-9][0-9]{0,3})$ ]] \
  || fehler "STATUS_WARTE_SEKUNDEN muss eine ganze Zahl von 0 bis 9999 sein."
[[ "$STATUS_VERSUCHE" =~ ^[1-9][0-9]{0,3}$ ]] \
  || fehler "STATUS_VERSUCHE muss eine ganze Zahl von 1 bis 9999 sein."

if [ -z "$COMPARTMENT_ID" ]; then
  [[ "$COMPARTMENT_NAME" =~ ^[A-Za-z0-9._-]+$ ]] \
    || fehler "COMPARTMENT_NAME enthält unerwartete Zeichen."
fi
[[ "$AD_NAME" =~ ^[A-Za-z0-9:_-]+$ ]] \
  || fehler "AD_NAME enthält unerwartete Zeichen."

TMP="$(mktemp -d "${TMPDIR:-/tmp}/orakel-vm.XXXXXX")" \
  || fehler "Temporäres Verzeichnis konnte nicht angelegt werden."

# Die OCI-Kommandozeile ist unter Windows ein eigenes Programm und kann mit
# /tmp/... nichts anfangen. Für file://-Argumente und die Schlüsseldatei den
# Pfad deshalb dort in Windows-Form umwandeln (Git Bash: cygpath).
TMP_OCI="$TMP"
if command -v cygpath >/dev/null 2>&1; then
  TMP_OCI="$(cygpath -m "$TMP")" || fehler "Temporärer Pfad konnte nicht umgewandelt werden."
fi

if [ ! -f "$SSH_PUB_DATEI" ]; then
  cat >&2 <<EOF
FEHLER: Öffentlicher SSH-Schlüssel nicht gefunden: $SSH_PUB_DATEI

So erzeugst du ihn auf deinem Windows-PC (im Ordner mit dem privaten Schlüssel):
  ssh-keygen -y -f .\\ssh-key-2026-12-26.key > .\\ssh-key-2026-12-26.pub

Lege die .pub-Datei in der Cloud Shell als ~/orakel-ssh.pub ab (Inhalt einfügen
oder hochladen und umbenennen: mv ~/ssh-key-2026-12-26.pub ~/orakel-ssh.pub)
und starte:
  SSH_PUB_DATEI=~/orakel-ssh.pub bash oracle-vm-retry.sh
EOF
  exit 1
fi
[ -r "$SSH_PUB_DATEI" ] || fehler "SSH-Schlüsseldatei ist nicht lesbar: $SSH_PUB_DATEI"

# Windows-Zeilenenden, NUL-Bytes (UTF-16) und BOM entfernen und leere Zeilen
# streichen; der private Schlüssel bleibt unangetastet auf dem eigenen Rechner.
tr -d '\000\r' < "$SSH_PUB_DATEI" \
  | sed -e '1s/^\xEF\xBB\xBF//' -e '1s/^\xFF\xFE//' -e '1s/^\xFE\xFF//' \
        -e '/^[[:space:]]*$/d' > "$TMP/ssh.pub"
if grep -q 'PRIVATE KEY' "$TMP/ssh.pub"; then
  fehler "Die Datei $SSH_PUB_DATEI enthält einen privaten Schlüssel. Gib nur die öffentliche .pub-Datei an (ssh-keygen -y ...)."
fi
grep -Eq '^(ssh-rsa|ssh-ed25519|ecdsa-sha2-nistp(256|384|521)|sk-ssh-ed25519@openssh\.com|sk-ecdsa-sha2-nistp256@openssh\.com)[[:space:]]+[A-Za-z0-9+/=]+' "$TMP/ssh.pub" \
  || fehler "In $SSH_PUB_DATEI steht kein gültiger öffentlicher SSH-Schlüssel (erwartet z. B. 'ssh-ed25519 AAAA...')."

info "Region: $REGION | Compartment: ${COMPARTMENT_NAME} | Availability Domain: $AD_NAME"
info "Öffentlicher SSH-Schlüssel: $SSH_PUB_DATEI"

# --- Compartment, Availability Domain und Image bestimmen ---

if [ -z "$COMPARTMENT_ID" ]; then
  COMPARTMENT_ID="$(oci_ iam compartment list --include-root --all \
    --query "data[?name=='$COMPARTMENT_NAME'].id | [0]" --raw-output)" \
    || fehler "Compartment $COMPARTMENT_NAME konnte nicht gelesen werden (siehe Meldung oben)."
fi
case "$COMPARTMENT_ID" in
  ocid1.tenancy.*|ocid1.compartment.*) ;;
  *) fehler "Compartment '$COMPARTMENT_NAME' wurde nicht gefunden. Prüfe COMPARTMENT_NAME oder setze COMPARTMENT_ID auf die OCID des Root-Compartments." ;;
esac
info "Compartment-OCID: $COMPARTMENT_ID"

AD_TREFFER="$(oci_ iam availability-domain list --compartment-id "$COMPARTMENT_ID" \
  --query "data[?name=='$AD_NAME'].name | [0]" --raw-output)" \
  || fehler "Availability Domain konnte nicht gelesen werden (siehe Meldung oben)."
[ "$AD_TREFFER" = "$AD_NAME" ] \
  || fehler "Availability Domain '$AD_NAME' wurde in Region $REGION nicht gefunden. Prüfe REGION und AD_NAME."

IMAGE_ID="$(oci_ compute image list --compartment-id "$COMPARTMENT_ID" \
  --operating-system "$IMAGE_OS" --shape "$SHAPE" --lifecycle-state AVAILABLE \
  --sort-by TIMECREATED --sort-order DESC --all \
  --query 'data[?contains("display-name", `"Ubuntu-24.04-Minimal-aarch64"`)] | max_by(@, &"time-created").id' \
  --raw-output)" \
  || fehler "Image-Liste konnte nicht gelesen werden (siehe Meldung oben)."
IMAGE_NAME="$(oci_ compute image list --compartment-id "$COMPARTMENT_ID" \
  --operating-system "$IMAGE_OS" --shape "$SHAPE" --lifecycle-state AVAILABLE \
  --sort-by TIMECREATED --sort-order DESC --all \
  --query 'data[?contains("display-name", `"Ubuntu-24.04-Minimal-aarch64"`)] | max_by(@, &"time-created")."display-name"' \
  --raw-output)" \
  || fehler "Image-Liste konnte nicht gelesen werden (siehe Meldung oben)."
case "$IMAGE_ID" in
  ocid1.image.*) ;;
  *) fehler "Kein passendes Image gefunden: $IMAGE_OS 24.04 Minimal aarch64 für $SHAPE in $REGION." ;;
esac
case "$IMAGE_NAME" in
  *"$IMAGE_MUSTER"*) ;;
  *) fehler "Unerwarteter Image-Name: '${IMAGE_NAME:-leer}'." ;;
esac
info "Image: $IMAGE_NAME"

# --- VCN und öffentliches Subnetz prüfen oder anlegen ---

SUB_IDS="$(oci_ network subnet list --compartment-id "$COMPARTMENT_ID" --all \
  --query 'data[?"lifecycle-state"!=`"TERMINATED"` && "lifecycle-state"!=`"TERMINATING"` && "cidr-block"==`"10.0.0.0/24"` && "prohibit-public-ip-on-vnic"==`false`].id | join(`"\n"`, @)' \
  --raw-output)" \
  || fehler "Subnetze konnten nicht gelesen werden (siehe Meldung oben)."

SUBNET_ID=""
VCN_ID=""
VCN_NAME=""
while IFS= read -r kandidat; do
  [ -n "$kandidat" ] || continue
  warten_bis_available "Subnetz $kandidat" network subnet get --subnet-id "$kandidat" \
    || continue
  lesen subnet_daten "Subnetz $kandidat" network subnet get --subnet-id "$kandidat" \
    --query '[data."route-table-id", data."vcn-id"] | join(`"\n"`, @)' \
    --raw-output || continue
  { read -r rt_id; read -r vcn_id; } <<< "$subnet_daten" || continue
  [ -n "${rt_id:-}" ] && [ -n "${vcn_id:-}" ] || continue
  warten_bis_available "Routentabelle $rt_id" network route-table get --rt-id "$rt_id" \
    || continue
  lesen route_ziel "Routentabelle $rt_id" network route-table get --rt-id "$rt_id" \
    --query 'data."route-rules"[?destination==`"0.0.0.0/0"`]."network-entity-id" | [0]' \
    --raw-output || continue
  case "$route_ziel" in
    ocid1.internetgateway.*) ;;
    *) continue ;;
  esac
  warten_bis_available "Internet-Gateway $route_ziel" network internet-gateway get --ig-id "$route_ziel" \
    || continue
  lesen igw_daten "Internet-Gateway $route_ziel" network internet-gateway get --ig-id "$route_ziel" \
    --query '[data."vcn-id", data."lifecycle-state"] | join(`"\n"`, @)' \
    --raw-output || continue
  lesen igw_aktiv "Zustand des Internet-Gateways $route_ziel" network internet-gateway get --ig-id "$route_ziel" \
    --query 'data."is-enabled"' --raw-output || continue
  { read -r igw_vcn; read -r igw_zustand; } <<< "$igw_daten" || continue
  if [ "${igw_vcn:-}" != "$vcn_id" ] || [ "${igw_zustand:-}" != "AVAILABLE" ]; then
    continue
  fi
  case "${igw_aktiv:-}" in
    true|True) ;;
    *) continue ;;
  esac
  SUBNET_ID="$kandidat"
  VCN_ID="$vcn_id"
  VCN_NAME="$(oci_ network vcn get --vcn-id "$vcn_id" \
    --query 'data."display-name"' --raw-output 2>/dev/null || true)"
  break
done <<< "$SUB_IDS"

if [ -n "$SUBNET_ID" ]; then
  info "Vorhandenes öffentliches Subnetz wird verwendet: ${VCN_NAME:-$VCN_ID}"
  info "Subnetz-OCID: $SUBNET_ID"
else
  # Ein früherer Lauf kann beim Netzaufbau abgebrochen sein. Dann liegt
  # eventuell schon ein VCN "orakel-vcn" (mit oder ohne Gateway, Routentabelle
  # und Subnetz). Dieses VCN wird wiederverwendet und nur fehlende Teile werden
  # ergänzt, damit kein zweites VCN entsteht (Always-Free-Limit: 2 VCNs).
  VCN_NAME="$NETZ_VCN_NAME"
  VCN_ID="$(oci_ network vcn list --compartment-id "$COMPARTMENT_ID" \
    --display-name "$VCN_NAME" --all \
    --query '(data[?"lifecycle-state"!=`"TERMINATED"` && "lifecycle-state"!=`"TERMINATING"`].id | [0]) || `""`' \
    --raw-output)" \
    || fehler "VCN-Liste konnte nicht gelesen werden (siehe Meldung oben)."
  if [ -n "$VCN_ID" ]; then
    ocid_pruefen vcn "$VCN_ID" "VCN"
    info "VCN $VCN_NAME aus einem früheren Lauf wird wiederverwendet: $VCN_ID"
    warten_bis_available "VCN $VCN_NAME" network vcn get --vcn-id "$VCN_ID" \
      || fehler "VCN $VCN_NAME konnte nicht gelesen werden."
  else
    info "Kein passendes VCN mit öffentlichem Subnetz $SUBNET_CIDR gefunden; lege neues VCN an"
    # --cidr-blocks (JSON-Liste) ist die aktuelle Option; --cidr-block ist bei
    # vcn create inzwischen abgekündigt.
    VCN_ID="$(oci_ network vcn create --compartment-id "$COMPARTMENT_ID" \
      --cidr-blocks "[\"$VCN_CIDR\"]" --display-name "$VCN_NAME" \
      --wait-for-state AVAILABLE --query 'data.id' --raw-output)" \
      || fehler "VCN konnte nicht angelegt werden (siehe Meldung oben). Prüfe ggf. das Always-Free-Limit von 2 VCNs."
    ocid_pruefen vcn "$VCN_ID" "VCN"
    info "VCN angelegt: $VCN_ID"
  fi

  IGW_ID="$(oci_ network internet-gateway list --compartment-id "$COMPARTMENT_ID" \
    --vcn-id "$VCN_ID" --display-name "$NETZ_IGW_NAME" --all \
    --query '(data[?"lifecycle-state"!=`"TERMINATED"` && "lifecycle-state"!=`"TERMINATING"`].id | [0]) || `""`' \
    --raw-output)" \
    || fehler "Internet-Gateways konnten nicht gelesen werden (siehe Meldung oben)."
  if [ -n "$IGW_ID" ]; then
    ocid_pruefen internetgateway "$IGW_ID" "Internet-Gateway"
    warten_bis_available "Internet-Gateway $IGW_ID" network internet-gateway get --ig-id "$IGW_ID" \
      || fehler "Internet-Gateway $IGW_ID konnte nicht gelesen werden."
    IGW_AKTIV="$(oci_ network internet-gateway get --ig-id "$IGW_ID" \
      --query 'data."is-enabled"' --raw-output)" \
      || fehler "Zustand des Internet-Gateways konnte nicht gelesen werden (siehe Meldung oben)."
    case "${IGW_AKTIV:-}" in
      true|True)
        info "Vorhandenes Internet-Gateway wird wiederverwendet: $IGW_ID"
        ;;
      false|False)
        # Eine VCN kann nur ein Internet-Gateway haben; ein deaktiviertes
        # vorhandenes Gateway wird eingeschaltet statt ein zweites anzulegen.
        info "Vorhandenes Internet-Gateway wird eingeschaltet: $IGW_ID"
        oci_ network internet-gateway update --ig-id "$IGW_ID" \
          --is-enabled true --force --wait-for-state AVAILABLE >/dev/null \
          || fehler "Internet-Gateway konnte nicht eingeschaltet werden (siehe Meldung oben). Das VCN bleibt liegen und wird beim nächsten Start wiederverwendet."
        ;;
      *)
        fehler "Internet-Gateway $IGW_ID hat einen unerwarteten Zustand (is-enabled='${IGW_AKTIV:-leer}')."
        ;;
    esac
  else
    IGW_ID="$(oci_ network internet-gateway create --compartment-id "$COMPARTMENT_ID" \
      --vcn-id "$VCN_ID" --is-enabled true --display-name "$NETZ_IGW_NAME" \
      --wait-for-state AVAILABLE --query 'data.id' --raw-output)" \
      || fehler "Internet-Gateway konnte nicht angelegt werden (siehe Meldung oben). Das VCN bleibt liegen und wird beim nächsten Start wiederverwendet."
    ocid_pruefen internetgateway "$IGW_ID" "Internet-Gateway"
    info "Internet-Gateway angelegt: $IGW_ID"
  fi

  printf '[{"destination":"0.0.0.0/0","destinationType":"CIDR_BLOCK","networkEntityId":"%s"}]\n' "$IGW_ID" \
    > "$TMP/route-rules.json"

  RT_ID="$(oci_ network route-table list --compartment-id "$COMPARTMENT_ID" \
    --vcn-id "$VCN_ID" --display-name "$NETZ_RT_NAME" --all \
    --query '(data[?"lifecycle-state"!=`"TERMINATED"` && "lifecycle-state"!=`"TERMINATING"`].id | [0]) || `""`' \
    --raw-output)" \
    || fehler "Routentabellen konnten nicht gelesen werden (siehe Meldung oben)."
  if [ -n "$RT_ID" ]; then
    ocid_pruefen routetable "$RT_ID" "Routentabelle"
    warten_bis_available "Routentabelle $RT_ID" network route-table get --rt-id "$RT_ID" \
      || fehler "Routentabelle $RT_ID konnte nicht gelesen werden."
    RT_ZIEL="$(oci_ network route-table get --rt-id "$RT_ID" \
      --query '(data."route-rules"[?destination==`"0.0.0.0/0"`]."network-entity-id" | [0]) || `""`' \
      --raw-output)" \
      || fehler "Routentabelle konnte nicht gelesen werden (siehe Meldung oben)."
    if [ "$RT_ZIEL" = "$IGW_ID" ]; then
      info "Vorhandene Routentabelle wird wiederverwendet: $RT_ID"
    else
      info "Vorhandene Routentabelle bekommt die Route 0.0.0.0/0 zum Internet-Gateway: $RT_ID"
      oci_ network route-table update --rt-id "$RT_ID" \
        --route-rules "file://$TMP_OCI/route-rules.json" --force \
        --wait-for-state AVAILABLE >/dev/null \
        || fehler "Routentabelle konnte nicht aktualisiert werden (siehe Meldung oben). Das VCN bleibt liegen und wird beim nächsten Start wiederverwendet."
    fi
  else
    RT_ID="$(oci_ network route-table create --compartment-id "$COMPARTMENT_ID" \
      --vcn-id "$VCN_ID" --display-name "$NETZ_RT_NAME" \
      --route-rules "file://$TMP_OCI/route-rules.json" \
      --wait-for-state AVAILABLE --query 'data.id' --raw-output)" \
      || fehler "Routentabelle konnte nicht angelegt werden (siehe Meldung oben). Das VCN bleibt liegen und wird beim nächsten Start wiederverwendet."
    ocid_pruefen routetable "$RT_ID" "Routentabelle"
    info "Routentabelle angelegt: $RT_ID"
  fi

  # Nur ein öffentliches Subnetz $SUBNET_CIDR verwenden, das schon an unserer
  # Routentabelle hängt (z. B. aus einem abgebrochenen Lauf); sonst neu anlegen.
  SUBNET_FILTER='(data[?"lifecycle-state"!=`"TERMINATED"` && "lifecycle-state"!=`"TERMINATING"` && "cidr-block"==`"'"$SUBNET_CIDR"'"` && "prohibit-public-ip-on-vnic"==`false` && "route-table-id"==`"'"$RT_ID"'"`].id | [0]) || `""`'
  SUBNET_ID="$(oci_ network subnet list --compartment-id "$COMPARTMENT_ID" \
    --vcn-id "$VCN_ID" --all --query "$SUBNET_FILTER" --raw-output)" \
    || fehler "Subnetze konnten nicht gelesen werden (siehe Meldung oben)."
  if [ -n "$SUBNET_ID" ]; then
    ocid_pruefen subnet "$SUBNET_ID" "Subnetz"
    info "Vorhandenes Subnetz im VCN wird wiederverwendet: $SUBNET_ID"
    warten_bis_available "Subnetz $SUBNET_ID" network subnet get --subnet-id "$SUBNET_ID" \
      || fehler "Subnetz $SUBNET_ID konnte nicht gelesen werden."
  else
    SUBNET_ID="$(oci_ network subnet create --compartment-id "$COMPARTMENT_ID" \
      --vcn-id "$VCN_ID" --cidr-block "$SUBNET_CIDR" --display-name "$NETZ_SUBNET_NAME" \
      --route-table-id "$RT_ID" --prohibit-public-ip-on-vnic false \
      --wait-for-state AVAILABLE --query 'data.id' --raw-output)" \
      || fehler "Öffentliches Subnetz konnte nicht angelegt werden (siehe Meldung oben). Das VCN bleibt liegen und wird beim nächsten Start wiederverwendet."
    ocid_pruefen subnet "$SUBNET_ID" "Subnetz"
    info "Subnetz angelegt: $SUBNET_ID"
  fi
  info "Hinweis: Die Standard-Security-List erlaubt SSH (22) und ausgehend alles; 80/443 später in der Konsole ergänzen."
fi

# --- Launch-Details vorbereiten ---

# Boot-Volume 50 GB und Balanced (10 VPU/GB) stehen in source-details; es
# werden keine zusätzlichen Block-Volumes angehängt. Shielded und Confidential
# Computing werden nicht gesetzt und bleiben damit beim Standard (aus).
printf '{"sourceType":"image","imageId":"%s","bootVolumeSizeInGBs":50,"bootVolumeVpusPerGB":10}\n' \
  "$IMAGE_ID" > "$TMP/source-details.json"

echo
info "Starte $SHAPE (2 OCPU, 12 GB RAM, 50 GB Boot-Volume, Balanced 10 VPU, öffentliche IPv4)"
info "Wartezeit zwischen Versuchen: ${WARTE_MIN}-${WARTE_MAX} Sekunden (Zufall)"
info "Strg+C beendet das Skript. Bei Kapazitätsmangel versucht es das Skript weiter."

versuch=0
INSTANZ_OCID=""
ZEITPUNKT=""
while :; do
  versuch=$((versuch + 1))
  info "[$(datum_utc)] Versuch $versuch"
  # --no-retry: keine mehrfachen SDK-Wiederholungen in einem Versuch; die
  # Wartezeit steuert das Skript selbst. --query liefert nur die OCID.
  if ausgabe="$(oci_ compute instance launch \
      --availability-domain "$AD_NAME" \
      --compartment-id "$COMPARTMENT_ID" \
      --display-name "$INSTANZ_NAME" \
      --shape "$SHAPE" \
      --shape-config '{"ocpus": 2, "memoryInGBs": 12}' \
      --subnet-id "$SUBNET_ID" \
      --assign-public-ip true \
      --source-details "file://$TMP_OCI/source-details.json" \
      --ssh-authorized-keys-file "$TMP_OCI/ssh.pub" \
      --is-pv-encryption-in-transit-enabled true \
      --query 'data.id' \
      --raw-output \
      --no-retry 2>&1)"; then
    instanz="$(printf '%s\n' "$ausgabe" | tr -d '\r' \
      | grep -Eo 'ocid1\.instance\.[A-Za-z0-9._-]+' | tail -n 1 || true)"
    case "$instanz" in
      ocid1.instance.*)
        INSTANZ_OCID="$instanz"
        ZEITPUNKT="$(datum_utc)"
        echo
        echo "=============================================================="
        echo "ERFOLG: Instanz wurde angelegt."
        echo "  Instanz-OCID:        $INSTANZ_OCID"
        echo "  Zeitpunkt (UTC):     $ZEITPUNKT"
        echo "  Name:                $INSTANZ_NAME"
        echo "  Availability Domain: $AD_NAME"
        echo "=============================================================="
        break
        ;;
      *)
        echo "Unerwartete Ausgabe von oci compute instance launch:" >&2
        printf '%s\n' "$ausgabe" >&2
        fehler "Die Instanz-Kennung fehlt oder ist ungültig. Das Skript stoppt."
        ;;
    esac
  fi

  if kapazitaetsfehler "$ausgabe"; then
    warte="$(zufalls_warten)"
    if ziel="$(date -u -d "+${warte} seconds" '+%H:%M:%S UTC' 2>/dev/null)"; then
      echo "[$(datum_utc)] Versuch $versuch: Oracle meldet keinen freien Platz (Out of host capacity). Nächster Versuch in ${warte} s (gegen ${ziel})."
    else
      echo "[$(datum_utc)] Versuch $versuch: Oracle meldet keinen freien Platz (Out of host capacity). Nächster Versuch in ${warte} s."
    fi
    sleep "$warte"
    continue
  fi

  echo >&2
  echo "Fehlerausgabe von Oracle:" >&2
  printf '%s\n' "$ausgabe" >&2
  fehler "Anderer Fehler beim Anlegen der Instanz (kein Kapazitätsfehler). Das Skript stoppt, damit die Ursache sichtbar ist."
done

# --- Auf Status RUNNING und öffentliche IP warten ---

info "Warte auf Status RUNNING und öffentliche IP (bis zu 5 Minuten)"
IP=""
ZUSTAND=""
for _ in {1..60}; do
  ZUSTAND="$(oci_ compute instance get --instance-id "$INSTANZ_OCID" \
    --query 'data."lifecycle-state"' --raw-output 2>/dev/null || true)"
  IP="$(oci_ compute instance list-vnics --instance-id "$INSTANZ_OCID" \
    --query 'data[0]."public-ip"' --raw-output 2>/dev/null || true)"
  if [ "$ZUSTAND" = "RUNNING" ] && ipv4_gueltig "$IP"; then
    break
  fi
  sleep 5
done
if ! ipv4_gueltig "$IP"; then
  IP=""
fi

echo
echo "Zusammenfassung"
echo "  Instanz-OCID:        $INSTANZ_OCID"
echo "  Zeitpunkt (UTC):     $ZEITPUNKT"
if [ -n "$IP" ]; then
  echo "  Öffentliche IP:      $IP"
else
  echo "  Öffentliche IP:      noch nicht verfügbar (in der OCI-Konsole unter Compute → Instanzen nachsehen)"
fi
echo "  Status:              ${ZUSTAND:-unbekannt}"

cat <<EOF

Nächste Schritte (das Skript richtet nichts weiter ein):
  1. SSH-Login von deinem Windows-PC (im Ordner mit dem privaten Schlüssel):
       ssh -i .\\ssh-key-2026-12-26.key ubuntu@${IP:-DEINE-IP}
  2. In der OCI-Konsole die Security List des Subnetzes prüfen:
       22/tcp für SSH (möglichst nur deine IP), 80/tcp und 443/tcp für 0.0.0.0/0.
       Die Standard-Security-List erlaubt SSH bereits; 80 und 443 fehlen noch.
  3. Weiter wie in docs/spider/ORACLE-MIGRATION.md, Abschnitte 3 bis 6:
       Deploy-Key für root, Bootstrap, Export von Railway, Import, Nachprüfung.
       Railway erst stoppen, wenn Oracle nachweislich läuft.
EOF
