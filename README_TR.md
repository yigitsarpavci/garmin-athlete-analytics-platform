# Garmin Connect Çoklu-Branş Sporcu Performans ve Analitik Platformu

Bu platform, Garmin Connect'ten (biyometrik saat sensörleri ve Firstbeat metrikleri) toplanan ham telemetriyi (93 gün, çoklu branş aktiviteleri, uyku ve gece HRV kayıtları, vücut ağırlığı, salon setleri ve 1 Hz `.fit` akışları) işleyen; antrenman yükü (ACWR) rehberliği, esnek haftalık plan, antrenman sonrası özet ve AI koç sunan yerel bir web panelidir (macOS için `WKWebView` masaüstü uygulaması olarak da paketlenir).

---

## Temel Mimari ve Sistem Özellikleri

1. **Arka Planda İstatistiksel Hesaplama, Ön Planda Sade Sporcu Dili:**
   - **Arka Planda:** Firstbeat Akut/Kronik Antrenman Yükü (ACWR / Gabbett bantları), Kardiyak Verimlilik Faktörü ($EF = \text{Hız} / \text{Nabız}$, m/atım), Garmin 28 günlük ortalama harcamasına dayalı günlük enerji ve makro hedefleri (`2,0 g/kg` protein, `0,9 g/kg` yağ) ve p-değerli Pearson korelasyon matrisi hesaplanır.
   - **Ön Planda:** Sporcuya ara formüller yerine doğrudan **Net Sonuç** ve **Yapılması Gereken Eylemler** pratik bir dille aktarılır.

2. **Kural Tabanlı Haftalık Dönemleme:**
   - **Kuvvet:** her zaman haftada 2 seans, Workout A / Workout B (tam vücut 5×5 bileşik hareketler) dönüşümlü; ilerleme hedefleri sporcunun kendi Garmin set geçmişinden türetilir.
   - **Koşu:** haftada 2-3 koşu tabanı. Tüm Firstbeat yük çubukları dolduğunda haftalık hedef bilinçli olarak 0-1'e düşebilir (aşırı yüklenme koruması).
   - **Fazladan hacim yerine deload:** tüm çubuklar doluysa ve Pazar'a kadar azalmayacaksa hafta sonuna kadar deload önerilir, ekstra salon seansı asla eklenmez.
   - **Koşu dili:** koşu önerileri Garmin Quick Workout isimleriyle (**İnterval**, **Tempo**, **Zone 2**) ve sporcunun kendi maksimum nabzının yüzdesi olarak türetilen nabız bantlarıyla verilir.

3. **8 Esnek Antrenman ve Toparlanma Şablonu:**
   - Workout A, Workout B, Zone 2, İnterval, Tempo ve 3 dinlenme/toparlanma şablonu için ısınma, set/tekrar sayıları, Garmin set geçmişinden hesaplanan ağırlık hedefleri (`+2.5 kg` / `+5.0 kg`), dinlenme süreleri, hedef RPE, koşu nabız bantları ve günlük makro beslenme hedefleri.

4. **AI Sporcu Koçu:**
   - Güncel antrenman yükünü, haftalık kotayı ve son seansları bağlam olarak kullanan sohbet arayüzü. Sırasıyla Google GenAI SDK (`GEMINI_API_KEY`), OpenAI SDK (`OPENAI_API_KEY`, `gpt-4o-mini`) ve kuruluysa yerel Antigravity `agy` CLI'ını dener; hiçbiri yoksa deterministik kural motoruyla yanıt verir.

5. **Yüksek Çözünürlüklü İkili FIT (`1 Hz`), Adaptif Oturum Koruma ve Demo Modu:**
   - **İkili FIT & Gece HRV (`app/engine/fit_stream_parser.py`):** `1 Hz` nabız, kadans, adım uzunluğu, yerle temas süresi (`GCT`) ve dikey salınımı çözer; motor ayrıca 5 dakikalık gece HRV (Garmin HRV tabanı için kullanılır) ve günlük solunum dosyalarını yükler.
   - **Kesintisiz Oturum & Tek Ekran Arayüz:** adaptif arka plan keep-alive döngüsü (4 dk'da bir kontrol, son Garmin temasından 14 dk geçmişse bağlanır) ile oturumu canlı tutar; tüm sayfalar (Genel Bakış, Branşlar, Geçmiş, Analizler) tek ekranda karanlık arayüzde sunulur.
   - **Sentetik Demo Modu:** Canlı Garmin oturumu olmadan denemek için `GARMIN_DEMO_MODE=1` veya `--demo` bayrağıyla `sample_data/` üzerinden çalıştırılabilir.

---

## Hızlı Başlangıç

### 1. macOS Masaüstü Uygulaması veya Web Paneli Olarak Başlatma

- **macOS Masaüstü Uygulaması (Sadece macOS 13+ / `WKWebView`):**
  ```bash
  bash macos/build_app.sh
  ```
  Masaüstü ve `~/Applications` klasörüne yerel macOS masaüstü uygulamasını (`Garmin 2.0.app`) kurar. Uygulamaya tıklandığında yerel sunucuyu otomatik başlatır, açıkken verileri güncel tutar ve pencere kapatıldığında arka plan sunucusunu da tamamen kapatır.
- **Web Arayüzü (macOS / Linux / Windows tarayıcıları):**
  ```bash
  # Canlı telemetriyle web panelini başlatın (Port: 8085)
  make run                       # veya ./scripts/run_app.sh

  # Sentetik demo verisiyle başlatın (sample_data/)
  python3 app/server.py --demo   # veya GARMIN_DEMO_MODE=1

  # Tarayıcınızda açın:
  http://localhost:8085
  ```
  `make run` POSIX kabuğu gerektirir; Windows'ta sunucuyu `python app/server.py` ile başlatın.

### 2. Test Süitini Çalıştırma (`103` Test, %72 Kapsam)
```bash
make test           # veya python3 tests/run_tests.py
```
*Birim, API, veri bütünlüğü, güvenlik ve arayüz sözleşmesi testlerini çalıştırır. `app/` kapsamı %72'dir (CI Python 3.10 ve 3.12'de çalışır, %70 altında başarısız olur, ruff ile kontrol eder ve güncel olmayan Tailwind CSS'i reddeder).*

### 3. Canlı Garmin Connect Telemetrisini Güncelleme
```bash
npx -y @etweisberg/garmin-connect-mcp   # bir kez: Garmin Connect MCP'yi kurup oturum açın
# Garmin Connect üzerinden son aktiviteler, uyku, tartı/kilo ve salon setlerini çeker:
make fetch          # veya node ./scripts/fetch_garmin_data.mjs
```
Veri çekici bu MCP'nin istemcisini ve kayıtlı oturumunu (`~/.garmin-connect-mcp/session.json`) kullanır.

---

## Tasarım Kararları ve Ödünleşimler

- **Standart kütüphane HTTP sunucusu.** `ThreadingHTTPServer` ile bağımlılıklar Python, pandas ve NumPy ile sınırlı kalır (yerel masaüstü uygulaması için avantaj); karşılığında yönlendirme, başlıklar ve istek sınırları elle yazılır.
- **Garmin yük değerlerinin doğrudan kullanımı.** Akut/kronik yük ve antrenman durumu Garmin'den (Firstbeat) alınır, yeniden hesaplanmaz; panel saatle tutarlı kalır, motor üstüne ACWR bantları ve plan kararlarını ekler.
- **Önce yerel çalışma.** Sunucu yalnızca `127.0.0.1` üzerinde dinler, farklı kaynaklı istekleri reddeder ve arayüz kütüphanelerini yerel tutar (CDN çağrısı yok). Tek istisna, bir LLM sağlayıcısı yapılandırıldığında veya `agy` CLI kuruluysa sohbet istemlerinin o sağlayıcıya gönderilmesidir.
- **Önce kural motoru, sonra LLM.** Planlar, eşikler ve özetler deterministik ve testlidir; AI koç yalnızca bunları açıklar ve anahtar olmadan da çalışır.
- **Tek sınıf yerine mixin mimarisi.** `GarminAthleteEngine` odaklı mixin sınıflarından (yük, kota, uyku, kuvvet, özet) oluşur; dosyalar küçük kalır ancak paylaşılan durum üzerinden bağlıdır.

## Bilinen Kısıtlar

- **Tek sporcu.** Tek profil ve tek veri klasörü vardır; çoklu kullanıcı desteği yoktur.
- **Resmi olmayan Garmin API bağımlılığı.** Senkronizasyon topluluk MCP sunucusu ve Garmin Connect web oturumu üzerinden çalışır; Garmin değişiklikleri canlı senkronizasyonu bozabilir (demo modu çalışmaya devam eder).
- **Tıbbi tavsiye değildir.** Eşikler literatürdeki genel kurallara dayanır, bireysel sakatlık öngörüsü değildir.
- **macOS uygulaması imzasızdır** (ad-hoc) ve yalnızca Apple Silicon içindir.

---

## Dizin Yapısı

```
garmin-athlete-analytics-platform/
├── app/                              # Web Uygulaması, Motor & Arayüz
│   ├── server.py                     # REST API ve HTTP Sunucusu
│   ├── garmin_engine.py              # Performans, ACWR ve Progresyon Motoru
│   ├── ai_coach.py                   # Çoklu sağlayıcılı AI koçluk servisi
│   ├── engine/                       # Modüler telemetri, kota, morfoloji katmanları
│   └── static/                       # Karanlık mod modüler Web Paneli
├── macos/                            # Yerel macOS WKWebView uygulaması (GarminApp.swift, build_app.sh)
├── tools/                            # Derleme araçları (build_css.sh)
├── sample_data/                      # GitHub klonları için sentetik demo verileri
├── data/                             # Yerel canlı Garmin verileri (gitignored)
│   └── archive/                      # Tekil aktivite arşiv JSON kayıtları
├── scripts/                          # Veri Çekme ve Başlatma Araçları
│   ├── run_app.sh                    # Web paneli başlatıcı
│   └── fetch_garmin_data.mjs         # Garmin Connect MCP veri çekme modülü
├── tests/                            # Otomatik Test Süiti
│   ├── run_tests.py
│   └── test_*.py                     # 8 dosya, 103 test
├── Makefile                          # Kısayol komutları (run, test, fetch, css, lint, clean)
├── README.md                         # İngilizce dokümantasyon
└── README_TR.md                      # Türkçe dokümantasyon
```

---

## REST API Uç Noktaları Rehberi

| Uç Nokta | Metot | Açıklama |
| :--- | :---: | :--- |
| `/api/status` | `GET` | Sunucu sağlık durumu, demo/canlı modu ve yuvarlanan oturum bilgisi. |
| `/api/session/keepalive` | `GET` / `POST` | `GET` yerel oturum durumunu okur, `POST` hemen bir keep-alive isteği gönderir. |
| `/api/overview` | `GET` | 93 günlük sporcu özeti, esnek haftalık kota, kilo, VO2 max ve uyku puanları. |
| `/api/post-workout-debrief` | `GET` | 5 maddelik antrenman sonrası özet (isteğe bağlı `?idx=` seçicisiyle). |
| `/api/daily-protocols` | `GET` | 8 esnek antrenman ve toparlanma şablonu (ağırlık ve beslenme hedefleriyle). |
| `/api/gym-history` | `GET` | Kayıtlı tüm kuvvet seanslarının sayfalı (`?limit=&offset=`) set, ağırlık ve 5×5 progresyon dökümü. |
| `/api/activities` | `GET` | Kayıtlı tüm Garmin aktiviteleri (branş filtresi destekli). |
| `/api/correlations` | `GET` | p-değerleriyle Pearson korelasyon matrisi. |
| `/api/progression` | `GET` | Haftalık koşu hacmi (2 vs 3 koşu), A/B 5×5 kuvvet ilerlemesi ve deload değerlendirmesi. |
| `/api/sync` | `POST` | Canlı Garmin senkronizasyonu veya yerel telemetri yenileme. |
| `/api/chat` | `POST` | Bağlam destekli AI koç sohbeti (Gemini / OpenAI / yerel `agy` CLI / kural motoru yedeği). |

## Sporcu Profili (kodda kişisel veri yok)

Yaş, boy, cinsiyet ve hedefler **kodda tutulmaz**; çalışma anında şu sırayla okunur: (1) `data/athlete_profile.json` (isteğe bağlı, kendi yazdığın geçersiz kılmalar; örnek: `athlete_profile.example.json`), (2) `make fetch` ile Garmin'den inen `data/raw_profile.json` (doğum tarihi → yaş, boy, cinsiyet, laktat eşiği nabzı), (3) nötr varsayılanlar (`/api/overview` içindeki `athlete.profile_missing` eksik alanları söyler).

Geri kalan her şey sporcunun **kendi Garmin verisinden** türetilir: kilo geçmişi, maks/dinlenik nabız, Zone 2 ve interval nabız bantları, Zone 2 / interval tempoları, nabız zonları, kuvvet başlangıç yükleri ve progresyon. İsteğe bağlı anahtarlar: `target_weight_kg`, `max_hr`, `lactate_threshold_hr`, `goal_5k_time`, `z2_goal_pace`, `z2_goal_date`. Aktivite penceresi ve Zone 2 hedef çizelgesi kendi tarih aralığından, Garmin verisinden veya profilden türetilir; kodda sabit tarih yoktur.

## Güvenlik ve Gizlilik

Panel kişisel sağlık verisi sunduğu için sunucu yalnızca bu bilgisayara kilitlidir:

- Sadece `127.0.0.1` üzerinde dinler; `Host` başlığı `localhost` / `127.0.0.1` / `::1` olmayan istekler reddedilir (DNS rebinding savunması).
- **CORS yoktur.** Farklı `Origin` veya `Sec-Fetch-Site: cross-site` içeren istekler `403` alır; tarayıcında açık başka bir site verini okuyamaz veya `/api/sync` tetikleyemez.
- `GET` uç noktalarının yan etkisi yoktur (yalnızca `POST /api/sync` ve `POST /api/session/keepalive` Garmin'e bağlanır). POST gövdesi 1 MB ile sınırlıdır.
- Arayüz **internetsiz** çalışır: Lucide ve fontlar sürümleri sabitlenmiş ve SHA-256 özetleriyle [`app/static/vendor/VENDOR.md`](app/static/vendor/VENDOR.md) içinde yerel olarak tutulur.
- **AI koç istisnası:** bir LLM sağlayıcısı (Gemini / OpenAI anahtarı veya kurulu `agy` CLI) varsa, antrenman ve sağlık bağlamını içeren sohbet istemleri o sağlayıcıya gönderilir. Hiçbiri yoksa yanıtlar yerel kural motorundan gelir.
- Kişisel telemetri `data/` klasöründedir (git'e girmez). Demo modu (`GARMIN_DEMO_MODE=1`) Garmin hesabına ve `data/` klasörüne dokunmaz.

## Dil ve Kurallar

- **Kod tanımlayıcıları, API anahtarları ve dosya adları İngilizcedir.** Sporcunun okuduğu metinler (arayüz, koç mesajları, motor docstring ve yorumları) bilinçli olarak **Türkçedir**. İngilizce README geliştiriciler içindir; bu dosya onun Türkçe karşılığıdır.
- Her değişiklikte `python3 -B tests/run_tests.py` yeşil kalmalıdır. CI, testleri Python 3.10 ve 3.12'de sentetik `sample_data/` ile çalıştırır.
- Bağımlılıklar: `pip install -r requirements.txt`.

