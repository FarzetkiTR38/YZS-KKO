# Muratpaşa kargo rotası

Senaryo 4 için tek araç, Antalya’nın Muratpaşa ilçesindeki 20 mağazanın her birine günde bir kez uğrar. Araç Sürat Kargo şubesinden çıkar ve son teslimattan sonra aynı şubeye döner. Model toplam sürüş mesafesini en aza indirir. Trafik, teslimat süresi ve mağazaların çalışma saatleri modelin dışında tutulmuştur.

## Örnek çözüm

| Yöntem | Toplam yol mesafesi |
| --- | ---: |
| En kısa tur, karma tamsayılı modelle doğrulandı | **46,516 km** |
| Karınca Kolonisi Optimizasyonu (varsayılan ayarlar) | 48,047 km |
| En yakın komşu | 49,082 km |

Seçilen tur en yakın komşu çözümüne göre **2,566 km (%5,23)** daha kısadır. Varsayılan ACO sonucu doğrulanan optimumun **%3,29** üzerindedir. Bu değerler depodaki OpenStreetMap/OSRM örneğine aittir.

~~~text
D00 → M09 → M14 → M20 → M16 → M18 → M19 → M17 → M15 → M13 → M12
    → M11 → M10 → M06 → M07 → M05 → M03 → M01 → M08 → M02 → M04 → D00
~~~

İsimler, adresler ve her etabın mesafesi uygulamadaki **Ziyaret sırası** sekmesinde ve [Senaryo 4 notebook’unda](Senaryo4.ipynb) yer alır. Optimizasyonun puanı yönlü matristeki etapların toplamıdır. Haritadaki etap çizgileri OSRM Route servisinden gelir ve toplamı 46,797 km’dir. Bu örnekte farkın büyük kısmı M05 → M03 için Route servisinin Table servisinden farklı bir yol döndürmesinden kaynaklanır.

## Kurulum

Python 3.11 veya 3.12 ile proje klasöründe şu komutları çalıştır.

~~~powershell
# Windows PowerShell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run main.py
~~~

~~~bash
# macOS / Linux
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m streamlit run main.py
~~~

Uygulama açılışta kayıtlı örneği hesaplar. Mağazaları, mesafe matrisini ve rota sırasını sekmelerde inceleyebilirsin. Kenar çubuğundaki karınca sayısı, iterasyon, α, β, ρ ve rastgelelik tohumunu değiştirip **Rotayı hesapla** düğmesine bas. İlk kez sonuç almak için API anahtarı gerekmez. OpenStreetMap haritasının arka planı ve Leaflet bileşenleri internet bağlantısı kullanır.

### Google Maps API ile canlı hesaplama

1. Kendi Google Cloud projen için faturalandırmayı yapılandır ve **Places API (New)**, **Routes API** ile **Maps Static API** servislerini etkinleştir.
2. Sunucu anahtarını Places API (New) ve Routes API ile sınırla. Ayrı bir tarayıcı anahtarını Maps Static API ve Streamlit adresinin web sitesi kısıtlamasıyla sınırla. Yerel adres örnekleri `http://localhost:8501/*` ve `http://127.0.0.1:8501/*`.
3. `.env.example` dosyasının kopyasını `.env` olarak kaydet ve değerleri yalnızca bu yerel dosyada doldur. Aynı adları tırnak içinde değerlerle `.streamlit/secrets.toml` dosyasında da kullanabilirsin. Sunucu anahtarı `GOOGLE_MAPS_API_KEY`, tarayıcı anahtarı `GOOGLE_MAPS_BROWSER_KEY` değişkenine yazılır. İki gizli dosya Git tarafından yok sayılır.
4. Streamlit’te veri kaynağı olarak **Google Maps API** seç ve **Rotayı hesapla** düğmesine bas. Mod her gönderimde depo dâhil 21 konumu doğrular ve 441 yönlü matris öğesi ister. Harita tarayıcıda doğrudan Google’dan yüklenir. Google çağrıları kullanım kotasına ve ücretlendirmeye tabidir.

Places Text Search mağaza adı, yakınlık ve ilçe bilgisiyle konumları eşleştirir. Routes Compute Route Matrix, `DRIVE` ve `TRAFFIC_UNAWARE` ayarlarıyla metre cinsinden değerleri döndürür. Adı uyuşmayan, tekrarlanan veya erişilemeyen durak hesaplamayı durdurur ve ilgili kod gösterilir. Compute Routes seçilen ziyaret sırasını Maps Static API üzerindeki çizgiye dönüştürür. Canlı sonuçlar proje verisine ve notebook’a yazılmaz. [Places API](https://developers.google.com/maps/documentation/places/web-service/text-search) · [Routes API](https://developers.google.com/maps/documentation/routes/compute_route_matrix) · [Maps Static API](https://developers.google.com/maps/documentation/maps-static/start) · [Google anahtar güvenliği](https://developers.google.com/maps/api-security-best-practices)

### Notebook

[Senaryo4.ipynb](Senaryo4.ipynb) dosyasını proje klasöründen Jupyter veya VS Code’da aç. Oluşturduğun Python ortamını kernel olarak seç ve hücreleri baştan sırayla çalıştır. İlk Markdown hücresine ad, soyad ve okul numaranı gir. İlk hücredeki GitHub bağlantısı bu reponun adresidir.

## Çözüm yöntemi

1. Depo `D00`, mağazalar `M01`–`M20` olarak kodlanır. Birim metredir. Tek yönler nedeniyle gidiş ve dönüş maliyetleri farklı olabilir.
2. Her karınca depodan başlar. Ziyaret edilmemiş bir durağı, feromon ile ters mesafenin ağırlıklı çarpımına (`τᵢⱼ^α × (1/dᵢⱼ)^β`) orantılı olasılıkla seçer. Son mağazadan depoya döner.
3. İterasyonun en iyi adayında 2-opt uygulanır. Bir bölüm ters çevrilirken iç kenarların yeni yönleri de maliyete katılır. Feromonlar `1 − ρ` oranıyla korunur ve kısa turlar kenarlarına daha çok feromon bırakır.
4. Kesin çözüm için her durakta bir çıkış ve bir giriş zorunludur. Karma tamsayılı çözücü, ayrı bir alt tur bulduğunda o alt turu engelleyen bir kısıt ekler ve modeli yeniden çözer. Tek bir optimal çevrim bulduğunda sonuç doğrulanır. Süre sınırında uygulama hesaplanmış geçerli turların en kısasını gösterir. [SciPy MILP belgeleri](https://docs.scipy.org/doc/scipy/reference/generated/scipy.optimize.milp.html)

Yerel veri seti Muratpaşa idari sınırında OpenStreetMap’te kayıtlı 20 mağaza ve bir kargo şubesi içerir. Her durak için OpenStreetMap nesne kimliği `data/muratpasa.json` dosyasındadır. Mesafe matrisi OSRM Table servisinin otomobil profiliyle hesaplanmıştır ve en hızlı yolların uzunluklarını verir. Optimum, bu matris maliyetleri için geçerlidir. Konum ve yol verisi © OpenStreetMap katkıcıları, ODbL. [OpenStreetMap lisansı](https://www.openstreetmap.org/copyright) · [OSRM API](https://project-osrm.org/docs/v5.24.0/api/)

| Dosya | İçerik |
| --- | --- |
| `main.py` | Parametre formu, sonuçlar ve Streamlit arayüzü |
| `core/ant_algorithm.py` | ACO, 2-opt ve en yakın komşu |
| `core/exact.py`, `core/route_plan.py` | Kesin doğrulama ve gösterilecek turun seçimi |
| `core/google_maps.py` | Google konum, matris ve harita istekleri |
| `visual/plotting.py` | Folium haritası ve Altair grafiği |
| `data/muratpasa.json` | Yerel veri, yönlü matris ve yol geometrisi |
| `Senaryo4.ipynb` | Açıklamalı, çalıştırılabilir örnek ve sonuçlar |
