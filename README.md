# NALAR AI

Layanan AI tanpa state (*stateless*) untuk platform pembelajaran NALAR. Layanan ini menyusun basis pengetahuan dari materi guru, merancang misi Socratic, memandu tanya-jawab siswa secara langsung, mengevaluasi sesi, dan merangkum wawasan kelas.

Satu-satunya pemanggil layanan ini adalah backend NALAR, melalui jaringan privat dengan header `X-Service-Key`. Layanan tidak memiliki database; seluruh data dikirim oleh backend pada setiap permintaan.

## Arsitektur

| Subsistem | Peran |
|---|---|
| **S1 Knowledge Base Builder** | Deteksi dan pemotongan bagian materi, ekstraksi konsep, deduplikasi, penyelarasan dengan Capaian Pembelajaran (CP), pembuatan miskonsepsi, dan draf CP nasional |
| **S2 Mission Designer** | Pemilihan konsep target, pembuatan misi (masalah jangkar, rubrik, bank pertanyaan) dengan kritik dan perbaikan otomatis, serta revisi misi |
| **S3 Socratic Prober** | Pemanasan sesi dan pemilihan pertanyaan berikutnya untuk setiap jawaban siswa, dengan penjaga agar jawaban tidak pernah dibocorkan |
| **S4 Session Evaluator** | Penilaian jawaban siswa berdasarkan rubrik, kutipan bukti, dan refleksi |
| **S5 Insight Synthesizer** | Narasi wawasan kelas dan rencana pengajaran per miskonsepsi |
| **Platform** | Gateway LLM (rute chat OpenAI-compatible dan messages), embeddings, registri prompt, retry, batas biaya, keamanan service key |

Setiap subsistem mengikuti lapisan `domain → application → infrastructure → api`. Aturan impor dijaga oleh `import-linter` (7 kontrak): batas lapisan untuk kelima subsistem, independensi antarsubsistem, dan inti `shared` yang murni.

Prompt disimpan sebagai berkas berversi (`*.vN.prompt`) di folder `prompts/` setiap subsistem. Registri selalu memuat versi tertinggi, dan setiap pemanggilan model mencatat `prompt@versi`, model, token, biaya, serta latensi di `invocations[]` pada respons.

## Endpoint

Semua endpoint selain `/health` membutuhkan header `X-Service-Key`.

| Metode | Path | Fungsi |
|---|---|---|
| GET | `/health` | Pemeriksaan kesehatan |
| POST | `/v1/embeddings` | Vektor embedding |
| POST | `/v1/s1/sections/detect` | Deteksi bagian materi |
| POST | `/v1/s1/sections/chunk` | Pemotongan bagian menjadi chunk |
| POST | `/v1/s1/concepts/extract` | Ekstraksi konsep |
| POST | `/v1/s1/concepts/dedupe` | Deduplikasi konsep |
| POST | `/v1/s1/concepts/align-cp` | Penyelarasan konsep dengan CP |
| POST | `/v1/s1/misconceptions/generate` | Pembuatan miskonsepsi |
| POST | `/v1/s1/curriculum/extract` | Draf pernyataan CP nasional |
| POST | `/v1/s2/targets/select` | Pemilihan konsep target misi |
| POST | `/v1/s2/missions/generate` | Pembuatan misi |
| POST | `/v1/s2/missions/revise` | Revisi misi |
| POST | `/v1/s3/runs/warm` | Pemanasan sesi langsung |
| POST | `/v1/s3/turns/next` | Pertanyaan Socratic berikutnya |
| POST | `/v1/s4/sessions/evaluate` | Evaluasi sesi siswa |
| POST | `/v1/s5/class-insight` | Wawasan kelas |
| POST | `/v1/s5/teaching-plan` | Rencana pengajaran |

Kontrak lengkap ada di `openapi.json` (17 path). Backend menyimpan salinan yang dipin; berkas ini harus tetap identik dengan salinan tersebut.

## Prasyarat

- Python 3.12
- [uv](https://docs.astral.sh/uv/)

## Menjalankan secara lokal

### 1. Pasang dependensi

```powershell
uv sync --locked
```

### 2. Buat konfigurasi

```powershell
Copy-Item .env.example .env
```

Isi `NALAR_AI_SERVICE_KEY` dengan nilai acak, misalnya:

```powershell
uv run python -c "import secrets; print(secrets.token_urlsafe(48))"
```

Untuk mencoba tanpa provider model (tanpa jaringan, tanpa biaya), set `NALAR_AI_LLM_PROVIDER=fake`.

### 3. Jalankan server

```powershell
uv run uvicorn --factory nalar_ai.main:create_app --host 127.0.0.1 --port 8000
```

### 4. Periksa layanan

```powershell
curl http://127.0.0.1:8000/health
```

Dokumentasi interaktif tersedia di `http://127.0.0.1:8000/docs`. Isi `x-service-key` melalui tombol **Authorize**.

## Menggunakan model nyata

Layanan memakai SumoPod melalui rute chat yang kompatibel dengan OpenAI.

| Variabel | Nilai |
|---|---|
| `NALAR_AI_LLM_PROVIDER` | `sumopod` |
| `NALAR_AI_SUMOPOD_API_KEY` | kunci API SumoPod |
| `NALAR_AI_SUMOPOD_API` | `chat` |
| `NALAR_AI_STRUCTURED_OUTPUT` | `native` |
| `NALAR_AI_MODEL_FAST` | `gpt-5.4-mini` |
| `NALAR_AI_MODEL_QUALITY` | `claude-sonnet-5` |
| `NALAR_AI_MODEL_JUDGE` | `qwen3.8-max` |
| `NALAR_AI_EMBEDDING_MODEL` | `text-embedding-3-small` |
| `NALAR_AI_EMBEDDING_DIMENSIONS` | `1536` |

Model lain membutuhkan harga di `src/nalar_ai/platform/llm/pricing.py`. Model embedding **tidak boleh diganti** setelah backend mengisi pustaka: embedding dari model berbeda membuat pencarian rusak tanpa pesan galat.

Periksa koneksi provider (biaya beberapa sen):

```powershell
uv run python scripts/sumopod_probe.py
```

## Keselamatan, keandalan, dan biaya

- **Tanpa bocoran jawaban.** Pertanyaan S2 dan S3 melewati penjaga leksikon dan kritik model; pertanyaan yang menyatakan hasil, aturan, atau mekanisme yang dinilai akan ditolak.
- **Input tidak tepercaya.** Materi guru dan jawaban siswa dibungkus sebagai data, tidak pernah sebagai instruksi.
- **Batas waktu per langkah.** Setiap langkah punya tenggat sendiri, misalnya giliran S3 `NALAR_AI_S3_TURN_BUDGET_SECONDS`, pembuatan S2 `NALAR_AI_S2_GENERATE_TIMEOUT_SECONDS`, dan kritik S2 `NALAR_AI_S2_CRITIC_TIMEOUT_SECONDS`.
- **Batas biaya per permintaan.** `NALAR_AI_MAX_COST_USD_PER_REQUEST` menghentikan permintaan yang melampaui anggaran.
- **Retry terukur.** Galat sementara dicoba ulang (`NALAR_AI_LLM_MAX_ATTEMPTS`); galat permanen langsung dilaporkan dengan kode yang jelas.

| HTTP | Kode | Arti |
|---|---|---|
| 401 | `unauthorized` | `X-Service-Key` salah atau kosong |
| 413 | `payload_too_large` | Unggahan melebihi `NALAR_AI_MAX_UPLOAD_BYTES` |
| 422 | `invalid_input`, `document_unreadable`, `section_too_large` | Permintaan atau dokumen tidak valid |
| 422 | `budget_exceeded` | Biaya melampaui `NALAR_AI_MAX_COST_USD_PER_REQUEST` |
| 500 | `internal_error` | Galat tak terduga di layanan |
| 502 | `ai_output_invalid` | Keluaran model gagal validasi atau ditolak pemeriksaan kualitas |
| 502 | `model_call_rejected` | Provider menolak pemanggilan |
| 503 | `upstream_unavailable` | Provider tidak tersedia atau tenggat terlampaui |

## Pemeriksaan pengembangan

Lima pemeriksaan yang sama dijalankan oleh CI (`.github/workflows/ci.yml`):

```powershell
uv run ruff format --check .
uv run ruff check .
uv run mypy
uv run lint-imports
uv run pytest
```

Tes memakai model palsu (`ScriptedLLM`, `HashingEmbedder`) dan tidak pernah memanggil provider. Evaluasi kualitas di `evals/s1` sampai `evals/s5` memanggil model nyata dan berbiaya; jalankan hanya bila diperlukan.

Perbarui kontrak setelah mengubah API:

```powershell
$env:NALAR_AI_SERVICE_KEY = "local-check"; $env:NALAR_AI_LLM_PROVIDER = "fake"
uv run python scripts/export_openapi.py
```

## Deployment

Layanan berjalan di Railway (region Singapura) tanpa domain publik dan hanya dapat diakses backend melalui jaringan privat.

- `railway.toml` mengatur builder Railpack, perintah Uvicorn, dan healthcheck `/health`.
- Variabel lingkungan wajib: `PORT=8080`, `NALAR_AI_ENVIRONMENT=staging`, `NALAR_AI_SERVICE_KEY`, `NALAR_AI_SUMOPOD_API_KEY`, dan konfigurasi model di atas.
- Backend memakai `NALAR_AI_BASE_URL=http://<nama-layanan>.railway.internal:8080` dengan service key yang sama.
- Setiap push ke `main` memicu deployment baru.

## Pemecahan masalah

| Gejala | Periksa |
|---|---|
| `uv sync --locked` gagal | `uv.lock` dan `pyproject.toml` harus dari commit yang sama |
| Server meminta `service_key` | `.env` belum ada atau `NALAR_AI_SERVICE_KEY` kosong |
| Provider 401 / 404 | Kunci API benar dan `NALAR_AI_SUMOPOD_API=chat`; jalankan `scripts/sumopod_probe.py` |
| Model ditolak karena tidak ada harga | Nama model berbeda dari tabel di atas |
| Backend tidak bisa menjangkau layanan | Proyek dan environment Railway sama, `PORT=8080`, service key identik; jika jaringan privat hanya IPv6, ubah host di `railway.toml` menjadi `::` |
| Giliran S3 lambat | `NALAR_AI_LLM_LIVE_CONCURRENCY` dan latensi provider di log |
| Pencarian pustaka tidak relevan | Model atau dimensi embedding berbeda antara pengisian pustaka dan layanan |

## Struktur repository

```
src/nalar_ai/
  shared/                 tipe inti murni, penjaga pertanyaan, provenance
  platform/               gateway LLM dan embedding, HTTP, registri prompt, retry
  subsystems/
    s1_knowledge_base/
    s2_mission_designer/
    s3_socratic_prober/
    s4_session_evaluator/
    s5_insight_synthesizer/
  container.py            perakitan dependensi
  main.py                 app factory FastAPI
tests/                    unit, integrasi, kontrak, dan fake pendukung
evals/                    evaluasi kualitas S1–S5 dengan model nyata
scripts/                  ekspor OpenAPI dan probe provider
openapi.json              kontrak API untuk backend
railway.toml              konfigurasi deployment
```
