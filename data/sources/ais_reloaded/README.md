## Scope and structure

This documentation provides a conceptual description of the published dataset. The data are released as well-documented CSV files (UTF-8 encoded) and are intended for reuse without reliance on the original PostgreSQL database or the web application. Implementation-specific details (database schema, indexes, ORM code) are intentionally excluded.

## Files included

- ais_lexicalvariant_past.csv
- ais_lexicalvariant_non_past.csv
- ais_aislocation.csv
- ais_aismap.csv
- ais_aisipaconversiondict.csv

## General notes

- All CSV files are encoded in UTF-8.
- Field delimiter: comma (`,`).
- Text fields are quoted when necessary.
- Missing values are represented as empty fields.
- Line endings: LF (`\n`).
- Checksums are provided as MD5 hashes for file integrity verification.

---

## Dataset metadata

- Title: AIS, reloaded: A Complete, Searchable Edition with a New Dialect Atlas of Southern Switzerland and Lombardy.
- Authors: Loporcaro Michele, Donzelli Giulia, Gasner Lisa, Idone Alice, Negrinelli Stefano, Pescarini Diego, Salvi Adriano, Schmid Stephan, Tisato Graziano, Zanini Chiara
- Institution: University of Zurich
- Year: 2026
- Version: 2.0.0
- Contact: loporcar@rom.uzh.ch

---

## Model descriptions

### AisIpaConversionDict (ais_aisipaconversiondict.csv, md5: 850cdcad0aac2d334561f570564f7242, size: 12K)

**Fields**
- `ais`: AIS transcription symbol (string, unique)
- `ipa`: IPA transcription (Unicode string)
- `type`: conversion type (`char` | `abbreviation`)

**Notes**
Lookup table used for AIS → IPA normalization. No foreign keys.

---

### AISMap (ais_aismap.csv, md5: 3940a503b25b552ad390075797463bdf, size: 276K)

**Fields**
- `map_id`: AIS map identifier (string)
- `map_int_id`: numeric map identifier
- `type`: map type (`M` = main map, `L` = legend, `C` = conjugation)
- `page`: page reference (string, nullable)
- `position`: position on page (string, nullable)
- `name_it`, `name_de`, `name_fr`: map labels in Italian, German, and French

**Notes**
Records are unique by (`map_id`, `page`, `position`).

---

### AISLocation (ais_aislocation.csv, md5: 5f5fdae3deee4f04498763bfdf712143, size: 28K)

**Fields**
- `ais_id`: AIS location identifier (integer, unique)
- `name`: location name
- `latitude`, `longitude`: geographic coordinates (WGS84)

**Notes**
Original geometry was stored as a PostGIS `Point` and exported as latitude/longitude.

---

### LexicalVariant (split into two files)

#### ais_lexicalvariant_past.csv (md5: 0fddc6abf161f9ad99afaa216695698f, size: 63M)
Contains records where:
- `period` is equal to `'past'` (including NULL values)

#### ais_lexicalvariant_present.csv (md5: 9ef7e37ce8f8f7904c052a8c67be156d, size: 12M)
Contains records where:
- `period` is not equal to `'past'` (including NULL values)

---

### Common structure for both lexicalvariant files

**Fields**
- `ais`: AIS transcription (string, nullable)
- `ipa`: IPA transcription (Unicode string)
- `audio`: audio file reference (string, nullable; see "Audio files" section)
- `period`: time-period label (`past` | `present` | NULL)
- `map_id`: AIS map identifier
- `location_ais_id`: AIS location identifier

**Constraints**
- Unique by (`ais`, `period`, `location_ais_id`, `map_id`)
- Unique by (`ipa`, `period`, `location_ais_id`, `map_id`)

**Notes**
- Data are split for convenience and analytical clarity.
- Foreign keys refer to:
  - `map_id` → AISMap
  - `location_ais_id` → AISLocation
- No database-level constraints are enforced in the CSV export.

---

## Audio files

Audio files referenced in the `audio` field are included in the dataset.

- File format: WAV
- Encoding: PCM 16-bit, 44.1 kHz
- Directory structure (after extraction): `audio/` (relative to dataset root)
- Packaging: audio files are distributed across multiple `.tar.gz` archives (e.g. `audio_part_001.tar.gz`)

Each archive contains a subset of the audio files while preserving the original directory structure: `audio/lexical_variants/normalized/*.wav`

To access the audio files:
1. Download the archive(s)
2. Extract using a standard tool (e.g. `tar -xzf audio_part_001.tar.gz`)
3. Extracted files will be placed under the `audio/` directory

The `audio` field in the CSV files contains relative file paths corresponding to this structure.

---

## License

This dataset is released under the Creative Commons Attribution Non Commercial Share Alike 4.0 International (CC BY-NC-SA 4.0) license.

---

## Citation

If you use this dataset, please cite:
Loporcaro Michele, Donzelli Giulia, Gasner Lisa, Idone Alice, Negrinelli Stefano, Pescarini Diego, Salvi Adriano, Schmid Stephan, Tisato Graziano, Zanini Chiara (2026). AIS, reloaded – Dataset. Version 1.0.0. 10.5281/zenodo.19832160.

---

## Data provenance

The dataset originates from the AIS project database and was exported from PostgreSQL. Data were transformed into CSV format for long-term preservation and reuse.
