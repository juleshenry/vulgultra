---
pretty_name: Anadil Ladino (Judeo-Spanish) Wordlist
task_categories:
- translation
language:
- lad
- tur
- eng
configs:
- config_name: lad-tur
  data_files:
  - split: train
    path: data/anadil-wordlist-lad-tur.csv
- config_name: lad-eng
  data_files:
  - split: train
    path: data/anadil-wordlist-lad-eng.csv
---

# Anadil Ladino (Judeo-Spanish) Wordlist

Anadil.org için hazırlanan Ladino kelime listeleri: Türkçe ve İngilizce karşılıklarıyla birlikte, toplam 13.754 kelime çifti. Her liste iki sütunlu bir CSV dosyasıdır; sütunlar dil kodlarıyla adlandırılmıştır (`lad,tur`), kodlama UTF-8'dir. Listeler ayrıca https://anadil.org/VeriSetleri adresinde yer alır.

**[English]** Anadil.org wordlists for Ladino (Judeo-Spanish), with Turkish and English equivalents: 13,754 word pairs in total. Each list is a two-column CSV file whose columns are named with language codes (`lad,tur`), encoded in UTF-8. The lists are also available at https://anadil.org/VeriSetleri.

## Dosyalar / Files

| Config | Hedef / Target | Çift / Pairs | Benzersiz lad | Benzersiz hedef / unique target | Dosya / File |
|---|---|---:|---:|---:|---|
| `lad-tur` | Türkçe / Turkish | 9,489 | 5,483 | 5,623 | `data/anadil-wordlist-lad-tur.csv` |
| `lad-eng` | İngilizce / English | 4,265 | 2,873 | 3,039 | `data/anadil-wordlist-lad-eng.csv` |

## Kullanım / Usage

```python
from datasets import load_dataset

ds = load_dataset("Anadilorg/Anadil_Ladino_Wordlist", "lad-tur", split="train")
print(ds[0])
```

## Örnek satırlar / Sample rows

`lad-tur`

| lad | tur |
|---|---|
| %benadam | kimse |
| %lason | dil |
| %lason | lisan |
| %ser niftar | zar |
| a | a |

`lad-eng`

| lad | eng |
|---|---|
| a | at |
| a | to |
| a | ugh |
| a immá | mamma mia |
| a immá | oh my god |

<!-- anadil-contact -->
## 🤝 Bize Ulaşın / Contact

Geri bildirim, hata bildirimi, katkı ve iş birliği için bize yazın: [anadilorg@gmail.com](mailto:anadilorg@gmail.com) · [anadil.org](https://anadil.org/Kurumsal/Iletisim) · [Hugging Face](https://huggingface.co/Anadilorg). Bu çalışma gönüllü katkılarla büyüyor.

*For feedback, bug reports, contributions and collaboration, write to us: [anadilorg@gmail.com](mailto:anadilorg@gmail.com) · [anadil.org](https://anadil.org/Kurumsal/Iletisim). This work grows through volunteer contributions.*
