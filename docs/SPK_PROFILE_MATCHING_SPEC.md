# SPK Profile Matching — Spesifikasi Teknis & Modul Matematika

**Sumber referensi:** `Profile_Matching_Kelompok_6_-_Final.xlsx` — sheet `Profile-Matching` (satu-satunya sheet, rentang `B1:N52`).
**Studi kasus:** Seleksi Penerima Beasiswa.
**Implementasi:** `app/Services/ProfileMatchingService.php`
**Test verifikasi:** `tests/Feature/ProfileMatchingCalculationTest.php`

Dokumen ini adalah hasil telaah sel-per-sel terhadap workbook: struktur data, formula asli, nilai hasil, serta skema database yang disarankan untuk Laravel.

---

## 1. Ringkasan Metode

Profile Matching membandingkan **kompetensi aktual** setiap alternatif dengan **profil standar (target)** yang telah ditetapkan. Selisih keduanya (*gap*) dikonversi menjadi bobot nilai, lalu dirata-rata per kelompok faktor (Core / Secondary) dan digabungkan dengan bobot persentase untuk menghasilkan nilai akhir dan ranking.

Alur perhitungan:

```
Nilai Profil ──► Gap = Nilai Profil - Nilai Standar ──► Bobot Gap (tabel konversi)
                                                              │
                              ┌───────────────────────────────┴──────────────────────────┐
                              ▼                                                          ▼
                    NCF = rata-rata bobot Core                          NSF = rata-rata bobot Secondary
                              └──────────────────────┬───────────────────────────────────┘
                                                     ▼
                              Nilai Total = (0.6 × NCF) + (0.4 × NSF)
                                                     ▼
                                                  Ranking
```

---

## 2. Entitas Data

### 2.1 Alternatif (Mahasiswa)

Sumber: `H16:I20` pada Excel.

| ID | Nama |
|---:|---|
| 1 | IQBAL |
| 2 | IRMA |
| 3 | GHANA |
| 4 | NURIL |

### 2.2 Kriteria & Jenis Faktor

Sumber: `B5:D9`.

| ID | Kode | Nama Kriteria | Jenis |
|---:|---|---|---|
| 1 | `ipk` | IPK | Core Factor |
| 2 | `penghasilan` | Penghasilan Orang Tua | Core Factor |
| 3 | `tanggungan` | Jumlah Tanggungan | Secondary Factor |
| 4 | `semester` | Semester | Secondary Factor |

Bobot faktor (`H22:I23`):

| Faktor | Bobot |
|---|---:|
| Core Factor | 0.6 (60%) |
| Secondary Factor | 0.4 (40%) |

> Catatan: Excel menetapkan faktor per **kriteria**, bukan bobot per kriteria. Karena masing-masing kelompok berisi tepat 2 kriteria, NCF/NSF adalah rata-rata sederhana (bobot kriteria di dalam kelompok sama).

### 2.3 Sub Kriteria (Skala Nilai 1–4)

Sumber: `B12:E28` (16 baris). Kolom `Nilai` adalah skala ordinal yang dipakai untuk menghitung gap.

**1. IPK**

| Sub Kriteria | Nilai |
|---|---:|
| `< 2.5` | 1 |
| `>= 2.5 dan < 3` | 2 |
| `>= 3 dan < 3.5` | 3 |
| `>= 3.5` | 4 |

**2. Penghasilan Orang Tua** — perhatikan arah skala: penghasilan **lebih kecil** mendapat nilai **lebih tinggi** (semakin rendah penghasilan, semakin layak menerima beasiswa).

| Sub Kriteria | Nilai |
|---|---:|
| `< 1,500,000` | 4 |
| `>= 1,500,000 dan <= 3,000,000` | 3 |
| `> 3,000,000 dan < 5,000,000` | 2 |
| `>= 5,000,000` | 1 |

**3. Jumlah Tanggungan**

| Sub Kriteria | Nilai |
|---|---:|
| `Jumlah <= 1` | 1 |
| `Jumlah 2` | 2 |
| `Jumlah 3` | 3 |
| `Jumlah > 3` | 4 |

**4. Semester** — nilai tertinggi diberikan pada semester 4 dan 6 (prioritas penerima beasiswa).

| Sub Kriteria | Nilai |
|---|---:|
| `Semeter <= 2 atau > 8` | 1 |
| `Semester 7 dan 8` | 2 |
| `Semester 3` | 3 |
| `Semester 4 dan 6` | 4 |

> Typo `Semeter` pada label Excel dipertahankan apa adanya agar cocok persis dengan string pembanding formula. Di database, label sebaiknya disimpan bersih dan pemetaan dilakukan lewat ID sub kriteria.

### 2.4 Profil Standar (Target)

Sumber: `H25:K30`. Nilai target **tidak diketik manual** — kolom `K` menurunkan nilai dari label sub kriteria yang dipilih di kolom `I` melalui formula `IF` bertingkat:

| Kriteria | Sub Kriteria Dipilih | Nilai Target | Formula `K` |
|---|---|---:|---|
| 1. IPK | `>= 3 dan < 3.5` | **3** | `=IF(I27="< 2.5",1,IF(I27=">= 2.5 dan < 3",2,IF(I27=">= 3 dan < 3.5",3,IF(I27=">= 3.5",4,""))))` |
| 2. Penghasilan Orang Tua | `>= 1,500,000 dan <= 3,000,000` | **3** | `=IF(I28="< 1,500,000",4,IF(I28=">= 1,500,000 dan <= 3,000,000",3,IF(I28="> 3,000,000 dan < 5,000,000",2,IF(I28=">= 5,000,000",1,""))))` |
| 3. Jumlah Tanggungan | `Jumlah 3` | **3** | `=IF(I29="Jumlah <= 1",1,IF(I29="Jumlah 2",2,IF(I29="Jumlah 3",3,IF(I29="Jumlah > 3",4,""))))` |
| 4. Semester | `Semester 4 dan 6` | **4** | `=IF(I30="Semeter <= 2 atau > 8",1,IF(I30="Semester 7 dan 8",2,IF(I30="Semester 3",3,IF(I30="Semester 4 dan 6",4,""))))` |

Target vektor: **`{ipk: 3, penghasilan: 3, tanggungan: 3, semester: 4}`**.

Implikasi desain: target profil cukup disimpan sebagai `sub_criteria_id` per kriteria; `target_value` dapat diturunkan dari sub kriteria tersebut (menghindari dua sumber kebenaran).

### 2.5 Tabel Konversi Gap → Bobot

Sumber: `H5:J14`.

| Selisih (Gap) | Bobot | Keterangan |
|---:|---:|---|
| 0 | 5 | Tak ada selisih (kompetensi sesuai kebutuhan) |
| 1 | 4.5 | Kelebihan 1 tingkat/level |
| -1 | 4 | Kekurangan 1 tingkat/level |
| 2 | 3.5 | Kelebihan 2 tingkat/level |
| -2 | 3 | Kekurangan 2 tingkat/level |
| 3 | 2.5 | Kelebihan 3 tingkat/level |
| -3 | 2 | Kekurangan 3 tingkat/level |
| 4 | 1.5 | Kelebihan 4 tingkat/level |
| -4 | 1 | Kekurangan 4 tingkat/level |

Karakteristik tabel: gap positif (kelebihan) selalu bernilai **lebih tinggi** daripada gap negatif dengan besar sama, tetapi **gap 0 selalu tertinggi (5)**. Gap di luar rentang `-4..4` tidak memiliki padanan dan harus ditolak.

Di Excel, kolom `K34:K49` menggunakan array formula `IFS` dengan 9 pasangan kondisi — identik dengan tabel di atas.

---

## 3. Rumus

### 3.1 Gap

```
Gap(i,k) = Nilai Profil Mahasiswa(i,k) − Nilai Profil Standar(k)
```

Excel: `J34 = H34 - I34`, dengan `H34 = F34` (nilai profil dari formula sub kriteria) dan `I34 = K27` (target).

### 3.2 Bobot Gap

```
Bobot(i,k) = GAP_WEIGHTS[ Gap(i,k) ]
```

Excel: `K34:K49` (array formula `IFS`).

### 3.3 NCF & NSF

```
NCF(i) = Σ Bobot(i,k) untuk k ∈ Core      / jumlah kriteria Core
NSF(i) = Σ Bobot(i,k) untuk k ∈ Secondary / jumlah kriteria Secondary
```

Excel: `M34 = AVERAGE(K34:K35)` (Core), `M36 = AVERAGE(K36:K37)` (Secondary), dst.

### 3.4 Nilai Total

```
Nilai Total(i) = (0.6 × NCF(i)) + (0.4 × NSF(i))
```

Excel: `N34 = (0.6 * M34) + (0.4 * M36)`.

### 3.5 Ranking

Urutkan menurun berdasarkan `Nilai Total`. Ranking 1 = nilai tertinggi.

Excel menampilkan pemenang via `INDEX/MATCH(MAX(...))` pada `I52`. Untuk nilai seri, `MATCH` mengembalikan kemunculan pertama; implementasi PHP menggunakan `usort` (stable sejak PHP 8) sehingga urutan input dipertahankan pada nilai yang sama — konsisten dengan perilaku Excel.

---

## 4. Data & Hasil Perhitungan Excel

Sumber nilai: `F` (nilai profil), `I` (target), `J` (gap), `K` (bobot), `M` (rata-rata), `N` (total), baris 34–49.

### 4.1 Detail per Mahasiswa

**IQBAL** (baris 34–37, total `N34 = 3.5`)

| Kriteria | Nilai | Target | Gap | Bobot | Faktor |
|---|---:|---:|---:|---:|---|
| IPK | 2 | 3 | -1 | 4 | Core |
| Penghasilan | 1 | 3 | -2 | 3 | Core |
| Tanggungan | 3 | 3 | 0 | 5 | Secondary |
| Semester | 1 | 4 | -3 | 2 | Secondary |

NCF = (4 + 3) / 2 = **3.5** · NSF = (5 + 2) / 2 = **3.5** · Total = 0.6×3.5 + 0.4×3.5 = **3.50**

**IRMA** (baris 38–41, total `N38 = 4.15`)

| Kriteria | Nilai | Target | Gap | Bobot | Faktor |
|---|---:|---:|---:|---:|---|
| IPK | 4 | 3 | 1 | 4.5 | Core |
| Penghasilan | 2 | 3 | -1 | 4 | Core |
| Tanggungan | 2 | 3 | -1 | 4 | Secondary |
| Semester | 3 | 4 | -1 | 4 | Secondary |

NCF = (4.5 + 4) / 2 = **4.25** · NSF = (4 + 4) / 2 = **4.0** · Total = 0.6×4.25 + 0.4×4.0 = **4.15**

**GHANA** (baris 42–45, total `N42 = 4.2`)

| Kriteria | Nilai | Target | Gap | Bobot | Faktor |
|---|---:|---:|---:|---:|---|
| IPK | 3 | 3 | 0 | 5 | Core |
| Penghasilan | 1 | 3 | -2 | 3 | Core |
| Tanggungan | 3 | 3 | 0 | 5 | Secondary |
| Semester | 3 | 4 | -1 | 4 | Secondary |

NCF = (5 + 3) / 2 = **4.0** · NSF = (5 + 4) / 2 = **4.5** · Total = 0.6×4.0 + 0.4×4.5 = **4.20**

**NURIL** (baris 46–49, total `N46 = 4.5`)

| Kriteria | Nilai (kolom H) | Target | Gap | Bobot | Faktor |
|---|---:|---:|---:|---:|---|
| IPK | 2 | 3 | -1 | 4 | Core |
| Penghasilan | 3 | 3 | 0 | 5 | Core |
| Tanggungan | **2** | 3 | -1 | 4 | Secondary |
| Semester | **4** | 4 | 0 | 5 | Secondary |

NCF = (4 + 5) / 2 = **4.5** · NSF = (4 + 5) / 2 = **4.5** · Total = 0.6×4.5 + 0.4×4.5 = **4.50**

### 4.2 Ranking Akhir

| Rank | Mahasiswa | NCF | NSF | Nilai Total |
|---:|---|---:|---:|---:|
| 1 | NURIL | 4.50 | 4.50 | **4.50** |
| 2 | GHANA | 4.00 | 4.50 | **4.20** |
| 3 | IRMA | 4.25 | 4.00 | **4.15** |
| 4 | IQBAL | 3.50 | 3.50 | **3.50** |

Pemenang (sesuai `I52`): *"Nilai tertinggi diperoleh oleh NURIL dengan total nilai 4,50"*.

### 4.3 Anomali Data yang Wajib Diketahui

Pada **baris 48 dan 49 (NURIL)**, kolom `H` berisi nilai hardcode yang **tidak sama** dengan hasil formula kolom `F`:

| Baris | Label sub kriteria (`E`) | Nilai dari formula (`F`) | Nilai yang dipakai (`H`) | Target (`I`) |
|---:|---|---:|---:|---:|
| 48 | `Jumlah 3` | 3 | **2** | 3 |
| 49 | `Semester 7 dan 8` | 2 | **4** | 4 |

Seluruh baris lain memenuhi `H = F`. Dampaknya besar:

| Interpretasi | Gap tanggungan/semester | NCF | NSF | Total |
|---|---|---:|---:|---:|
| Mengikuti kolom **H** (dipakai Excel) | -1, 0 | 4.5 | 4.5 | **4.50** |
| Mengikuti label kolom **E** | 0, -2 | 4.5 | 4.0 | **4.30** |

**Keputusan implementasi:** service dan test mengikuti **kolom H**, yaitu nilai yang benar-benar dipakai Excel untuk menghasilkan ranking 4.50, sehingga hasil identik 100% sesuai Definition of Done. Nilai H adalah *input data* yang di-hardcode; label `E` pada dua baris itu dianggap tidak konsisten. Temuan ini didokumentasikan agar dapat dikonfirmasi ke penyusun Excel (Kelompok 6) — bukan diperbaiki diam-diam, karena mengubahnya akan mengubah hasil ranking.

---

## 5. Skema Database (Laravel)

### 5.1 Entity Relationship

```mermaid
erDiagram
    ALTERNATIVES ||--o{ ASSESSMENTS : "dinilai pada"
    CRITERIA     ||--o{ SUB_CRITERIA : "memiliki skala"
    CRITERIA     ||--o{ ASSESSMENTS : "dinilai lewat"
    CRITERIA     ||--o{ TARGET_PROFILES : "memiliki target"
    SUB_CRITERIA ||--o{ TARGET_PROFILES : "dipilih sebagai target"
    SUB_CRITERIA ||--o{ ASSESSMENTS : "menentukan nilai"
    ALTERNATIVES ||--o{ CALCULATION_RESULTS : "memperoleh"

    ALTERNATIVES {
        bigint id PK
        string code UK
        string name
        timestamps
    }
    CRITERIA {
        bigint id PK
        string code UK
        string name
        enum type "core|secondary"
        unsignedTinyInteger position
        timestamps
    }
    SUB_CRITERIA {
        bigint id PK
        bigint criteria_id FK
        string label
        tinyint value "skala 1-4"
        timestamps
    }
    TARGET_PROFILES {
        bigint id PK
        bigint criteria_id FK
        bigint sub_criteria_id FK
        timestamps
    }
    ASSESSMENTS {
        bigint id PK
        bigint alternative_id FK
        bigint criteria_id FK
        bigint sub_criteria_id FK
        timestamps
    }
    GAP_WEIGHTS {
        bigint id PK
        tinyint gap UK
        decimal weight
        string description
    }
    CALCULATION_RESULTS {
        bigint id PK
        bigint alternative_id FK
        decimal ncf
        decimal nsf
        decimal total
        unsignedInteger rank
        timestamps
    }
```

### 5.2 Rancangan Migration

```php
// alternatives
Schema::create('alternatives', function (Blueprint $table) {
    $table->id();
    $table->string('code')->unique();
    $table->string('name');
    $table->timestamps();
});

// criteria
Schema::create('criteria', function (Blueprint $table) {
    $table->id();
    $table->string('code')->unique();
    $table->string('name');
    $table->enum('type', ['core', 'secondary']);
    $table->unsignedTinyInteger('position')->default(0);
    $table->timestamps();
});

// sub_criteria
Schema::create('sub_criteria', function (Blueprint $table) {
    $table->id();
    $table->foreignId('criteria_id')->constrained()->cascadeOnDelete();
    $table->string('label');
    $table->unsignedTinyInteger('value'); // skala 1-4
    $table->timestamps();
    $table->unique(['criteria_id', 'value']);
});

// target_profiles (profil standar per periode)
Schema::create('target_profiles', function (Blueprint $table) {
    $table->id();
    $table->foreignId('criteria_id')->constrained()->cascadeOnDelete();
    $table->foreignId('sub_criteria_id')->constrained()->cascadeOnDelete();
    $table->timestamps();
    $table->unique('criteria_id');
});

// assessments (nilai profil aktual tiap alternatif)
Schema::create('assessments', function (Blueprint $table) {
    $table->id();
    $table->foreignId('alternative_id')->constrained()->cascadeOnDelete();
    $table->foreignId('criteria_id')->constrained()->cascadeOnDelete();
    $table->foreignId('sub_criteria_id')->constrained()->cascadeOnDelete();
    $table->timestamps();
    $table->unique(['alternative_id', 'criteria_id']);
});

// gap_weights
Schema::create('gap_weights', function (Blueprint $table) {
    $table->id();
    $table->tinyInteger('gap')->unique();
    $table->decimal('weight', 3, 1);
    $table->string('description')->nullable();
});

// calculation_results (snapshot hasil, opsional untuk histori)
Schema::create('calculation_results', function (Blueprint $table) {
    $table->id();
    $table->foreignId('alternative_id')->constrained()->cascadeOnDelete();
    $table->decimal('ncf', 4, 2);
    $table->decimal('nsf', 4, 2);
    $table->decimal('total', 4, 2);
    $table->unsignedInteger('rank');
    $table->timestamps();
});
```

**Catatan desain:**

- `assessments.sub_criteria_id` adalah sumber nilai (1–4). Nilai numerik tidak diduplikasi di `assessments` agar tidak ada dua sumber kebenaran.
- `target_profiles` menyimpan pilihan sub kriteria; `target_value` diturunkan dari `sub_criteria.value`, sama seperti formula `K27:K30`.
- `gap_weights` membuat tabel konversi dapat diubah tanpa deploy kode. Service saat ini memakai konstanta `GAP_WEIGHTS` (pure PHP, tanpa DB) sesuai scope task; tabel DB disarankan untuk fase CRUD.
- Bobot faktor 0.6/0.4 cukup disimpan di `config/spk.php` karena bersifat global per metode, bukan per kriteria.
- `calculation_results` hanya diperlukan bila ingin menyimpan histori perhitungan per periode. Untuk perhitungan on-the-fly, service mengembalikan array tanpa menyentuh DB.

### 5.3 Contoh Seeder (data Excel)

```php
// criteria
[
    ['code' => 'ipk', 'name' => 'IPK', 'type' => 'core', 'position' => 1],
    ['code' => 'penghasilan', 'name' => 'Penghasilan Orang Tua', 'type' => 'core', 'position' => 2],
    ['code' => 'tanggungan', 'name' => 'Jumlah Tanggungan', 'type' => 'secondary', 'position' => 3],
    ['code' => 'semester', 'name' => 'Semester', 'type' => 'secondary', 'position' => 4],
]

// target_profiles (sub kriteria terpilih)
// ipk => '>= 3 dan < 3.5' (3)
// penghasilan => '>= 1,500,000 dan <= 3,000,000' (3)
// tanggungan => 'Jumlah 3' (3)
// semester => 'Semester 4 dan 6' (4)

// assessments (kolom H Excel — perhatikan anomali NURIL baris 48-49)
// IQBAL : ipk=2, penghasilan=1, tanggungan=3, semester=1
// IRMA  : ipk=4, penghasilan=2, tanggungan=2, semester=3
// GHANA : ipk=3, penghasilan=1, tanggungan=3, semester=3
// NURIL : ipk=2, penghasilan=3, tanggungan=2, semester=4
```

---

## 6. Modul Matematika — `ProfileMatchingService`

### 6.1 Konstanta

| Konstanta | Nilai | Padanan Excel |
|---|---|---|
| `GAP_WEIGHTS` | `[0=>5, 1=>4.5, -1=>4, 2=>3.5, -2=>3, 3=>2.5, -3=>2, 4=>1.5, -4=>1]` | `H6:I14` |
| `CORE_FACTOR_WEIGHT` | `0.6` | `I22` |
| `SECONDARY_FACTOR_WEIGHT` | `0.4` | `I23` |

### 6.2 Kontrak API

```php
$service = new ProfileMatchingService;

$results = $service->calculate(
    criteria: [
        'ipk' => 'core',
        'penghasilan' => 'core',
        'tanggungan' => 'secondary',
        'semester' => 'secondary',
    ],
    targets: [
        'ipk' => 3,
        'penghasilan' => 3,
        'tanggungan' => 3,
        'semester' => 4,
    ],
    alternatives: [
        ['id' => 1, 'name' => 'IQBAL', 'values' => ['ipk' => 2, 'penghasilan' => 1, 'tanggungan' => 3, 'semester' => 1]],
        // ...
    ],
);
```

Nilai balik (sudah terurut menurun berdasarkan `total`):

```php
[
    [
        'id' => 4,
        'name' => 'NURIL',
        'gaps' => ['ipk' => -1, 'penghasilan' => 0, 'tanggungan' => -1, 'semester' => 0],
        'weights' => ['ipk' => 4.0, 'penghasilan' => 5.0, 'tanggungan' => 4.0, 'semester' => 5.0],
        'ncf' => 4.5,
        'nsf' => 4.5,
        'total' => 4.5,
        'rank' => 1,
    ],
    // ...
]
```

### 6.3 Perilaku & Validasi

| Kondisi | Perilaku |
|---|---|
| Target kriteria tidak ada | `InvalidArgumentException` |
| Nilai alternatif untuk kriteria tidak ada | `InvalidArgumentException` |
| Gap di luar `-4..4` | `InvalidArgumentException` |
| Jenis kriteria selain `core`/`secondary` | `InvalidArgumentException` |
| Kelompok Core atau Secondary kosong | `InvalidArgumentException` (pembagian nol) |
| Nilai seri | Urutan input dipertahankan (PHP stable sort), sejalan dengan `MATCH` Excel |
| Tipe nilai | Cast gap ke `int` sebelum lookup (input Excel selalu integer 1–4) |

### 6.4 Presisi Angka

Perhitungan memakai `float` PHP tanpa pembulatan antara, persis seperti Excel yang menyimpan hasil penuh lalu hanya **menampilkan** 2 desimal. Contoh: `0.6 × 4.25 + 0.4 × 4` secara biner bernilai `4.1500000000000004`, dan Excel menampilkan `4,15`. Test membandingkan dengan toleransi `1e-12` untuk NCF/NSF/Total, serta membandingkan format tampilan 2 desimal (`4.50`, `4.20`, `4.15`, `3.50`) untuk memastikan kesetaraan visual.

---

## 7. Cakupan Test

`tests/Feature/ProfileMatchingCalculationTest.php`:

| Test | Yang diverifikasi | Sumber Excel |
|---|---|---|
| `test_gap_and_gap_weights_match_excel` | 16 gap + 16 bobot gap | `J34:K49` |
| `test_ncf_nsf_and_total_match_excel` | 4× NCF, 4× NSF, 4× total | `M34:M49`, `N34:N46` |
| `test_ranking_matches_excel` | Urutan & rank NURIL > GHANA > IRMA > IQBAL | `N34:N49`, `I52` |
| `test_total_value_rounded_to_two_decimals_matches_excel` | Tampilan 2 desimal | `I52` (`TEXT(...,"0,00")`) |
| `test_gap_weight_table_matches_excel` | 9 pasangan tabel konversi | `H6:I14` |
| `test_gap_outside_conversion_table_is_rejected` | Gap 5 ditolak | — (di luar tabel) |
| `test_unknown_criteria_type_is_rejected` | Jenis faktor tidak valid ditolak | — (validasi) |

Jalankan:

```bash
php artisan test --filter=ProfileMatchingCalculationTest
```

---

## 8. Pemetaan Sel Excel → Implementasi

| Excel | Isi | Implementasi |
|---|---|---|
| `B5:D9` | Daftar kriteria & jenis faktor | parameter `$criteria` |
| `B12:E28` | Sub kriteria & nilai 1–4 | tabel `sub_criteria` (masukan `values`) |
| `H6:I14` | Tabel konversi gap | `ProfileMatchingService::GAP_WEIGHTS` |
| `I22:I23` | Bobot CF/SF | `CORE_FACTOR_WEIGHT` / `SECONDARY_FACTOR_WEIGHT` |
| `H27:K30` | Profil standar + formula nilai | parameter `$targets` |
| `F34:F49` | Nilai profil hasil formula sub kriteria | `values` alternatif (dari `assessments`) |
| `H34:H49` | Nilai profil yang dipakai | `values` alternatif (lihat §4.3) |
| `J34:J49` | Gap | `result['gaps']` |
| `K34:K49` | Bobot gap | `result['weights']` |
| `M34:M35`, `M36:M37`, `M38:M39`, `M40:M41`, `M42:M43`, `M44:M45`, `M46:M47`, `M48:M49` | Rata-rata per faktor | `result['ncf']`, `result['nsf']` |
| `N34`, `N38`, `N42`, `N46` | Nilai total | `result['total']` |
| `I52` | Pemenang | `results[0]` |
