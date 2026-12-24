#!/usr/bin/env bash
# Günlük kontrolün son adımı: dünkü haber telefonlara gitmiş mi, dünkü yayın yolda kalmış mı?
# Ortam: DEPLOY (apply.sh'nin sonucu: true ya da false; apply.sh hata verdiyse boş), GH_TOKEN, SITE_URL, BIZIM_API, BIZIM_SIFRE
set -euo pipefail
cd "$(dirname "$0")/.."
uyar() { echo "::warning::$1"; }

# Dünden kalan haber, yayını hâlâ takılı olsa da gider: ürünün listeden çıktığını bilmek, ekranda görmekten önemli
# (uygulama "daha yeni bir liste var" der). Aynı haber aynı telefona bir kez gider; sunucu izler.
python3 -I scripts/duyur.py liste site/data.json 1

# true: bugünün değişikliğini, yayını bitince pages.yml bildirir. Boş: bugün kayıt yapılamadı, yarın yeniden denenir.
[ "${DEPLOY:-}" = false ] || exit 0

durum=$(python3 -I scripts/duyur.py canli site/data.json "$SITE_URL")
echo "Yayındaki liste: $durum"
acik=$(gh issue list --label yayin-hatasi --state open --json number --jq '.[0].number // empty' || true)
case "$durum" in
  eski)
    if [ "$(python3 -I scripts/duyur.py saat site/data.json)" -lt 1 ]; then echo "Yayını sürüyor."; exit 0; fi
    uyar "Son liste yayınlanamamış; yayın yeniden başlatıldı."
    gh workflow run pages.yml --ref main || uyar "Yayın başlatılamadı; yarın yeniden denenir."
    if [ -z "$acik" ]; then
      gh label create yayin-hatasi --color D93F0B --force > /dev/null 2>&1 || true
      gh issue create --title "Yeni liste yayınlanamadı" --label yayin-hatasi \
        --body "Dernek listelerindeki son değişiklik kaydedildi ama uygulamada yayınlanamadı (çoğunlukla bir test düştüğü için). Yayın yeniden başlatıldı ve her gün yeniden denenecek; değişikliğin haberi telefonlara yine gider. Ayrıntı: Actions → Sayfayı yayınla. Yayınlanınca bu bildirim kendiliğinden kapanır." \
        || uyar "GitHub bildirimi açılamadı."
    fi ;;
  ayni)
    python3 -I scripts/duyur.py liste site/data.json
    if [ -n "$acik" ]; then gh issue close "$acik" --comment "Liste yayınlandı." || true; fi ;;
esac
