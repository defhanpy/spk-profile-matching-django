# SPK Profile Matching — Seleksi Beasiswa (Django 6)

Sistem Pendukung Keputusan (SPK) berbasis web menggunakan metode **Profile Matching** untuk seleksi penerima beasiswa, dibangun dengan framework **Python / Django 6** dan arsitektur UI responsif berbasis **Boron Admin Template**.

---

## 📌 Gambaran Sistem

Metode **Profile Matching** menghitung selisih (*gap*) antara kompetensi/nilai aktual kandidat dengan profil standar (target) yang telah ditentukan, kemudian mengonversinya menjadi bobot nilai. Evaluasi dibagi menjadi dua kelompok faktor:
- **Core Factor (CF)**: Kriteria utama yang paling dominan (bobot default: 60%).
- **Secondary Factor (SF)**: Kriteria pendukung (bobot default: 40%).

### Alur Perhitungan:
```
Nilai Profil Aktual ──► Gap = Nilai Aktual - Nilai Standar ──► Bobot Nilai Gap
                                                                    │
                             ┌──────────────────────────────────────┴──────────────────────────────────────┐
                             ▼                                                                             ▼
                NCF = Rata-rata Bobot Core                                                    NSF = Rata-rata Bobot Secondary
                             └──────────────────────────────────────┬──────────────────────────────────────┘
                                                                    ▼
                                                 Nilai Total = (0.6 × NCF) + (0.4 × NSF)
                                                                    ▼
                                                                Ranking
```

### Tabel Konversi Nilai Gap:
| Selisih (*Gap*) | Bobot Nilai | Keterangan |
|:---:|:---:|---|
| 0 | 5.0 | Tidak ada selisih (kompetensi sesuai target) |
| 1 | 4.5 | Kompetensi individu kelebihan 1 tingkat |
|-1 | 4.0 | Kompetensi individu kekurangan 1 tingkat |
| 2 | 3.5 | Kompetensi individu kelebihan 2 tingkat |
|-2 | 3.0 | Kompetensi individu kekurangan 2 tingkat |
| 3 | 2.5 | Kompetensi individu kelebihan 3 tingkat |
|-3 | 2.0 | Kompetensi individu kekurangan 3 tingkat |
| 4 | 1.5 | Kompetensi individu kelebihan 4 tingkat |
|-4 | 1.0 | Kompetensi individu kekurangan 4 tingkat |

---

## 📊 Kriteria Studi Kasus

Berdasarkan dataset studi kasus beasiswa:
1. **IPK** (Core Factor, Target: `>= 3 dan < 3.5` [Nilai 3])
2. **Penghasilan Orang Tua** (Core Factor, Target: `>= 1.5jt s/d <= 3jt` [Nilai 3])
3. **Jumlah Tanggungan** (Secondary Factor, Target: `Jumlah 3` [Nilai 3])
4. **Semester** (Secondary Factor, Target: `Semester 4 dan 6` [Nilai 4])

---

## 🚀 Fitur Utama

- **Dashboard**: Ringkasan metrik kandidat, kriteria aktif, dan ranking teratas penerima beasiswa.
- **Manajemen Kriteria & Bobot**: Penyesuaian target standar, kelompok faktor Core/Secondary, dan bobot kalkulasi dinamis.
- **Manajemen Kandidat**: CRUD data alternatif kandidat beasiswa.
- **Input Penilaian**: Form penilaian interaktif dengan Select2 dropdown yang terintegrasi langsung dengan sub-kriteria.
- **Perhitungan Transparan**: Tampilan matriks nilai riil, matriks gap, matriks pembobotan, NCF, NSF, nilai total, dan ranking.

---

## 🛠️ Instalasi & Menjalankan

### Kebutuhan Sistem:
- Python >= 3.12
- `uv` package manager (atau `pip`)

### Langkah Instalasi:
```bash
# Clone repository
git clone https://github.com/defhanpy/spk-profile-matching-django.git
cd spk-profile-matching-django

# Menggunakan uv (direkomendasikan)
uv sync

# Migrasi database
uv run python manage.py migrate

# Seeding data awal studi kasus beasiswa
uv run python manage.py seed_profile_matching

# Jalankan development server
uv run python manage.py runserver
```

Buka browser di `http://127.0.0.1:8000`.

---

## 🧪 Pengujian (Pytest)

Aplikasi dilengkapi test suite komprehensif (46 tests):
```bash
uv run pytest -v
```

---

## 📄 Lisensi

Open-source di bawah lisensi [MIT License](LICENSE).
