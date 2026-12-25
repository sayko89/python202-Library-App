<p align="center">
  <img src="docs/images/kapak.png" alt="Library App kapağı: bir raf kitap ve bir ISBN barkodu" width="100%">
</p>

<p align="center">
  <b>ISBN ile kitap ekleyen küçük bir kütüphane uygulaması: hem terminalde hem API olarak çalışır.</b>
</p>

<p align="center">
  <a href="https://github.com/sayko89/python202-Library-App/actions/workflows/tests.yml"><img alt="Testler" src="https://github.com/sayko89/python202-Library-App/actions/workflows/tests.yml/badge.svg"></a>
  <img alt="Python 3.10+" src="https://img.shields.io/badge/python-3.10%2B-1f5a52">
  <img alt="FastAPI" src="https://img.shields.io/badge/API-FastAPI-1f5a52">
  <img alt="Veri: Open Library" src="https://img.shields.io/badge/veri-Open%20Library-b5412f">
</p>

<p align="center">
  <a href="#kurulum">Kurulum</a> &nbsp;·&nbsp;
  <a href="#kullanım">Kullanım</a> &nbsp;·&nbsp;
  <a href="#nasıl-çalışır">Nasıl çalışır?</a> &nbsp;·&nbsp;
  <a href="#testler">Testler</a> &nbsp;·&nbsp;
  <a href="#sınırlar">Sınırlar</a>
</p>

Kitabın ISBN numarasını yazıyorsun; uygulama başlığı ve yazarı [Open Library](https://openlibrary.org/developers/api)'den alıp `library.json` dosyasına kaydediyor. API anahtarı gerekmiyor.

Bu proje, Global AI Hub Python 202 Bootcamp'in bitirme projesi. Üç aşamada yazdım: önce komut satırında çalışan nesne yönelimli bir kitap listesi, sonra dış API'den veri çekme, en son FastAPI ile kendi servisim.

## Kurulum

Python 3.10 ya da üstü gerekir.

```bash
git clone https://github.com/sayko89/python202-Library-App.git
cd python202-Library-App
python -m venv .venv
.venv\Scripts\activate          # Mac/Linux: source .venv/bin/activate
pip install -r requirements.txt
```

## Kullanım

### Terminal

```bash
python main.py
```

<p align="center">
  <img src="docs/images/terminal.png" alt="Terminal çıktısı: ISBN ile Fantastic Mr. Fox ekleniyor, sonra yazar adıyla aranıyor" width="640">
</p>

### API

```bash
uvicorn api:app --reload
```

Sunucu açıkken <http://127.0.0.1:8000/docs> adresinde bütün istekler tarayıcıdan denenebilir.

<p align="center">
  <img src="docs/images/docs.png" alt="FastAPI'nin ürettiği /docs sayfası ve dört endpoint" width="760">
</p>

| İstek | Ne yapar |
|---|---|
| `GET /books` | Kitapları listeler |
| `GET /books?q=orwell` | Başlıkta ve yazar adında arar |
| `GET /books/{isbn}` | Tek kitabı getirir |
| `POST /books` | ISBN'i Open Library'de bulup kaydeder |
| `DELETE /books/{isbn}` | Kitabı siler |

`POST /books` isteğinin gövdesi ve yanıtı:

```json
{ "isbn": "0-14-032872-6" }
```
```json
{ "title": "Fantastic Mr. Fox", "author": "Roald Dahl", "isbn": "9780140328721" }
```

| Hata kodu | Anlamı |
|---|---|
| `404` | Kitap Open Library'de ya da kütüphanede yok |
| `409` | Bu ISBN zaten kayıtlı |
| `422` | ISBN geçersiz (kontrol basamağı tutmuyor) |
| `502` | Open Library'ye ulaşılamadı |

## Nasıl çalışır?

```
main.py (menü)  ─┐
                 ├─→  library.py  ─→  services/openlibrary_client.py  ─→  openlibrary.org
api.py (FastAPI) ┘        │
                          └─→  library.json
```

Menü ve API aynı `Library` sınıfını kullanır; ekleme ve silme kuralları tek yerde durur.

1. **ISBN kontrolü.** Tire ve boşluklar atılır, kontrol basamağı doğrulanır, ISBN-10 on üç haneye çevrilir. Aynı kitap iki farklı yazımla iki kez eklenemez.
2. **Kitabı bulma.** Open Library'nin `/isbn/...` adresi asıl kayda yönlendirir. İlk sürüm bu yönlendirmeyi takip etmediği için kitapları "bulunamadı" sayıyordu.
3. **Yazarı bulma.** Bazı baskı kayıtlarında yazar yok (örneğin *1984*, 9780451524935). O zaman baskının bağlı olduğu eser kaydına bakılır.
4. **Kaydetme.** Liste önce geçici bir dosyaya yazılır, sonra `library.json`'ın yerine konur. Dosya bir şekilde bozulmuşsa silinmez, `library.json.bozuk-...` adıyla saklanır.

| Dosya | İçinde ne var |
|---|---|
| `book.py` | `Book` sınıfı ve ISBN doğrulama |
| `library.py` | Ekleme, silme, arama, dosyaya kaydetme |
| `services/openlibrary_client.py` | Open Library istekleri |
| `main.py` | Terminal menüsü |
| `api.py` | FastAPI endpoint'leri |
| `tests/` | Testler |

## Testler

```bash
pytest
```

31 test var ve internete çıkmazlar: Open Library'nin gerçek kayıtlarından kısaltılmış yanıtlar kullanırlar. Gerçek servisi de denemek için `OPENLIBRARY_LIVE` ortam değişkenine `1` ver (PowerShell'de `$env:OPENLIBRARY_LIVE=1`); atlanan 32. test o zaman çalışır.

## Sınırlar

- Kayıtlar tek bir JSON dosyasında. Menü ve API aynı anda açıkken ikisi de değişiklik yaparsa son yazan diğerini ezer.
- API'de kullanıcı girişi yok, kendi bilgisayarında çalıştırmak için.
- Open Library'de olmayan kitap elle eklenemiyor.
- Yazar adı Open Library'de nasıl kayıtlıysa öyle gelir; *Crime and Punishment*'ın yazarı Kiril harfleriyle görünür.
