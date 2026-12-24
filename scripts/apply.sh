#!/usr/bin/env bash
# Günlük kontrolün sonucunu uygular: dosyaları kaydeder, son kontrol tarihini sunucuya yazar, gerekirse bildirim (issue)
# açar, sayfanın yeniden yayınlanıp yayınlanmayacağını GITHUB_OUTPUT'a yazar.
# Liste değişmediyse sayfa yalnızca haftada bir yeniden yayınlanır: her yayın telefona bütün dosyaları yeniden indirtir.
# (Haftalık kayıt aynı zamanda depoyu hareketli tutar: GitHub 60 gün hareketsiz deponun zamanlanmış işlerini durdurur.)
# Telefon bildirimi buradan değil, sayfa yayınlandıktan sonra gönderilir (pages.yml → scripts/duyur.py liste).
# GitHub Actions içinde çalışır (GH_TOKEN, GITHUB_OUTPUT ortamda olmalı).
set -euo pipefail
B=out/build
SITE_URL="${SITE_URL:-}"
action=$(python3 -I -c "import json;print(json.load(open('$B/summary.json'))['action'])")
missing=$(python3 -I -c "import json;print(len(json.load(open('$B/summary.json')).get('missing', [])))")
gecen=$(python3 -I scripts/duyur.py yas site/data.json)          # son tam kontrolün üstünden geçen gün (sunucudaki kayıt)
haftalik=$(python3 -I -c "
import datetime, json
t = datetime.datetime.fromisoformat((lambda d: d.get('checked') or d['generated'])(json.load(open('site/data.json', encoding='utf-8'))))
print(1 if datetime.datetime.now(t.tzinfo) - t > datetime.timedelta(days=6, hours=12) else 0)")   # depodaki tarih bir haftalık oldu mu?
python3 -I scripts/report.py "$B" "$SITE_URL" "$gecen"
kind=$(cat "$B/kind.txt")
deploy=false
today=$(TZ=Europe/Istanbul date +%Y-%m-%d)

push() { git push origin HEAD:main || { git pull --rebase origin main && git push origin HEAD:main; }; }
# GitHub bildirimi ve yedek, listenin yayınından önemli değildir: takılırlarsa uyarı yazılır, iş sürer
uyar() { echo "::warning::$1"; }

git config user.name "github-actions[bot]"
git config user.email "41898282+github-actions[bot]@users.noreply.github.com"

case "$action" in
  publish)
    cp "$B/data.json" site/data.json
    cp "$B/pages.json" raw/pages.json
    # eksik kaynakla yayın: "son kontrol", sunucudaki son tam kontroldür (depodaki tarih bir haftaya kadar geride olabilir)
    if [ "$missing" != 0 ]; then python3 -I scripts/duyur.py tarih site/data.json || uyar "Son kontrol tarihi güncellenemedi."; fi
    git add site/data.json raw/pages.json site/reports.json
    if [ "$kind" = "degisiklik" ]; then msg="Listeler güncellendi ($today)"; else msg="Kaynak sayfa düzenlendi, ürün satırları aynı ($today)"; fi
    if git commit -m "$msg"; then push; deploy=true; fi
    ;;
  checked_only)
    if [ "$haftalik" = 1 ]; then
      cp "$B/data.json" site/data.json
      git add site/data.json site/reports.json
      if git commit -m "Son kontrol: $today (değişiklik yok)"; then push; deploy=true; fi
    else
      echo "Değişiklik yok; sayfa yeniden yayınlanmadı (haftada bir yayınlanır)."
    fi
    ;;
  *)
    echo "Yayın yok: $action"
    ;;
esac

# iki derneğin bütün sayfaları alındıysa günlük kontrol tarihi sunucuya yazılır; uygulama "Son kontrol"ü oradan okur
if { [ "$action" = "checked_only" ] || [ "$action" = "publish" ]; } && [ "$missing" = "0" ]; then
  python3 -I scripts/duyur.py kontrol site/data.json
fi

# analiz raporu listesi tek başına değiştiyse (ör. dernek sayfası alınamadı ama rapor sayfası alındı)
if ! git diff --quiet -- site/reports.json; then
  git add site/reports.json
  if git commit -m "Analiz raporu listesi güncellendi ($today)"; then push; deploy=true; fi
fi

if [ "$kind" != "sessiz" ]; then
  color=b60205; [ "$kind" = "degisiklik" ] && color=0b7a42
  gh label create "$kind" --color "$color" --force >/dev/null 2>&1 || true
  title=$(cat "$B/issue_title.txt")
  open_no=""
  if [ "$kind" != "degisiklik" ]; then   # aynı sorun için açık bildirim varsa altına yaz (her gün değil, haftada en çok bir kez)
    open_no=$(gh issue list --label "$kind" --state open --json number --jq '.[].number' | head -n1 || true)
  fi
  if [ -n "$open_no" ]; then
    son=$(gh issue view "$open_no" --json updatedAt --jq '.updatedAt' || true)
    if [ -z "$son" ] || [ $(( $(date +%s) - $(date -d "$son" +%s) )) -gt 561600 ]; then   # 6,5 gün
      gh issue comment "$open_no" --body-file "$B/issue.md" || uyar "GitHub bildirimine yazılamadı."
    else
      echo "Bu sorun için açık bildirim var (#$open_no); yeniden yazılmadı."
      kind=sessiz
    fi
  else
    gh issue create --title "$title" --body-file "$B/issue.md" --label "$kind" || uyar "GitHub bildirimi açılamadı."
  fi
fi

# isteğe bağlı Telegram / web kancası bildirimi
if [ "$kind" != "sessiz" ]; then
  bash scripts/notify.sh "$(cat "$B/issue_title.txt")" "$B/issue.md"
fi

# tüm kaynaklar yeniden alınabildiyse açık "kaynak-hatasi" bildirimlerini kapat
if { [ "$action" = "checked_only" ] || [ "$action" = "publish" ]; } && [ "$missing" = "0" ]; then
  for n in $(gh issue list --label kaynak-hatasi --state open --json number --jq '.[].number' 2>/dev/null || true); do
    gh issue close "$n" --comment "Kaynaklar $today tarihinde yeniden alındı." || true
  done
fi

# kişisel kısmın (Bizim listemiz, tepkiler, dokunma kayıtları, mekân notları) haftalık şifreli yedeği; site dışında durur
# (her pazartesi ve elle çalıştırınca)
if [ -n "${BIZIM_API:-}" ] && [ -n "${YEDEK_SIFRE:-}" ] && { [ "$(TZ=Europe/Istanbul date +%u)" = 1 ] || [ "${GITHUB_EVENT_NAME:-}" = workflow_dispatch ]; }; then
  if python3 -I scripts/yedek.py al "$BIZIM_API" yedek/kisisel.enc; then
    if [ -n "$(git status --porcelain -- yedek/kisisel.enc)" ]; then
      git add yedek/kisisel.enc
      if git commit -m "Kişisel kısmın şifreli yedeği ($today)"; then push || uyar "Yedek gönderilemedi; gelecek hafta yeniden denenir."; fi
    fi
  fi
fi

echo "deploy=$deploy" >> "$GITHUB_OUTPUT"
echo "Sonuç: $action / $kind / yayın=$deploy"
