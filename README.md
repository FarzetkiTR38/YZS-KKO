# Muratpaşa Kargo Rotası

## Uygulamayı çalıştırma

Python 3.12 kuruluysa proje klasöründe PowerShell’i açıp şu komutları sırayla çalıştırıyorum.

~~~powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run main.py
~~~

Tarayıcıda terminalde çıkan **Local URL** adresini açıyorum. Uygulama kayıtlı veriyi kullandığı için API anahtarı girmem gerekmiyor. Denemek için sol menüden karınca ve iterasyon sayısını değiştirip **Rotayı hesapla** düğmesine basıyorum.

## Notebook’u çalıştırma

[Senaryo4.ipynb](Senaryo4.ipynb) dosyasını VS Code’da açıyorum. Sağ üstten `.venv` Python ortamını seçip **Run All** düğmesine basıyorum.
