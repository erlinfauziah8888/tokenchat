# tokenchat

Chat web lokal untuk model AI apa pun yang kompatibel dengan OpenAI API (Ollama, LM Studio, OpenAI, OpenRouter, dan lainnya), dengan **penghitung token dan estimasi biaya** per percakapan.

- Satu file Python, tanpa dependensi (Python 3.8+)
- API key disimpan di server lokal, tidak dikirim ke browser
- Hanya mendengarkan `127.0.0.1`
- Total token tersimpan di `usage.json`

## Pakai

Model lokal gratis (Ollama):

```bash
LLM_BASE_URL=http://localhost:11434/v1 LLM_MODEL=llama3.2 python tokenchat.py
```

API berbayar:

```bash
LLM_BASE_URL=https://api.openai.com/v1 LLM_API_KEY=sk-... LLM_MODEL=gpt-4o-mini \
PRICE_IN_PER_M=0.15 PRICE_OUT_PER_M=0.60 python tokenchat.py
```

Buka http://127.0.0.1:8080

## Variabel lingkungan

| Nama | Fungsi | Default |
|---|---|---|
| `LLM_BASE_URL` | Endpoint kompatibel OpenAI | `http://localhost:11434/v1` |
| `LLM_API_KEY` | API key | kosong |
| `LLM_MODEL` | Nama model | `llama3.2` |
| `PRICE_IN_PER_M` / `PRICE_OUT_PER_M` | Harga USD per 1 juta token | `0` |
| `PORT` | Port web | `8080` |

## Catatan

Jangan ekspos ke internet tanpa autentikasi dan HTTPS. Estimasi biaya hanya perkiraan dari harga yang Anda isi sendiri.

## Ide pengembangan

Streaming balasan, simpan riwayat chat, ganti model dari UI, ekspor CSV pemakaian, dukungan beberapa provider sekaligus.

## Lisensi

MIT
