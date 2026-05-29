# 🧾 Bill Splitter

A local Streamlit app that takes a photo of a restaurant bill, extracts every line item using an **open-source vision-language model running entirely on your machine** (via [Ollama](https://ollama.com)), and helps you split the total among friends with flexible per-person rules.

No bill data ever leaves your laptop.

---

## ✨ Features

- 📸 **Upload a photo of the bill** (JPG/PNG/WEBP) — phone photo, screenshot, or scan.
- 🤖 **Local OCR via Qwen2.5-VL** — extracts item name, qty, unit price, and classifies each line as `food` or `drink`. Also picks up taxes (GST/VAT) and service charges.
- ✏️ **Editable review table** — fix anything the model got wrong before computing the split.
- ⚖️ **Flexible split modes**:
  - Split everything equally, OR
  - Set **Food** and **Drinks** independently to `equal` or `individual`
- 🥃 **Per-unit allocation** — when an item has qty > 1 (e.g. 8 Cabo Coconuts), assign exact units to each person. Unallocated units are auto-split equally.
- 💰 **Proportional taxes/tips** — extras are distributed based on each person's pre-tax subtotal.
- 👥 **Per-person totals** displayed on screen.

---

## 📋 Prerequisites

- **Python 3.9+**
- **Ollama** — to run the vision model locally. Install from [ollama.com](https://ollama.com).
- ~8 GB free disk space for the model (Qwen2.5-VL-7B is ~6 GB).
- 16 GB RAM recommended (8 GB works with the smaller `qwen2.5vl:3b`).

---

## 🚀 Setup

### 1. Clone the repo
```bash
git clone https://github.com/<your-username>/bill-splitter.git
cd bill-splitter
```

### 2. Install Ollama and pull the vision model
Install Ollama from [ollama.com](https://ollama.com) (one-click installer for macOS / Windows / Linux), then:

```bash
ollama pull qwen2.5vl:7b
```

If your machine is on the lighter side, use a smaller variant instead:
```bash
ollama pull qwen2.5vl:3b      # ~3 GB, faster but a bit less accurate
# or
ollama pull minicpm-v:8b      # alternative compact VLM
```

> Make sure the Ollama server is running. On macOS/Windows it starts automatically after install. On Linux: `ollama serve &`.

### 3. Set up the Python environment
```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 4. Run the app
```bash
streamlit run app.py
```

The app opens at <http://localhost:8501>.

---

## 🧑‍🍳 How to use

1. **Add people** in the sidebar (one name per line).
2. **Upload bill** → click **🔍 Parse bill with VLM**. First parse takes ~10–30 seconds depending on hardware; subsequent ones are faster (model stays warm in memory).
3. **Review items** in the table — fix any misreads, delete phantom rows, adjust the tax/service total.
4. **Pick split rules**:
   - Check *Split everything equally* for the simple case, OR
   - Set Food and Drinks independently. Example: `Food: equal`, `Drinks: individual` if only some people drank.
5. For items in *individual* mode:
   - **qty = 1** → multi-select who shared it.
   - **qty > 1** → enter how many units each person consumed.
6. **Each person's share** appears at the bottom.

---

## 🛠️ Configuration

You can swap the VLM model from the sidebar at runtime — just type any model name you've pulled with `ollama pull`. The app will use it on the next parse.

Tested with:
| Model | Size | Speed | Accuracy on receipts |
|---|---|---|---|
| `qwen2.5vl:7b` (default) | ~6 GB | Medium | Excellent |
| `qwen2.5vl:3b` | ~3 GB | Fast | Good |
| `minicpm-v:8b` | ~5 GB | Medium | Good |
| `llama3.2-vision:11b` | ~8 GB | Slow | Good |

---

## 📂 Project structure

```
bill-splitter/
├── app.py              # Streamlit UI
├── ocr.py              # Ollama VLM call + JSON parsing
├── splitter.py         # Pure split math (no UI deps; testable)
├── requirements.txt
└── README.md
```

---

## 🐞 Troubleshooting

**`ConnectionError` when parsing**
Ollama server isn't running. Start it with `ollama serve` (Linux) or open the Ollama app (macOS/Windows).

**`model 'qwen2.5vl:7b' not found`**
You haven't pulled the model. Run `ollama pull qwen2.5vl:7b`.

**Parse is very slow**
Switch to `qwen2.5vl:3b` in the sidebar. Performance is much better with a GPU/Apple Silicon.

**Item totals don't match the bill**
The model returns unit prices; line totals are computed in code. Edit any row directly in the review table — your edits override the model.

---

## 🧱 Tech stack

- [Streamlit](https://streamlit.io) — UI
- [Ollama](https://ollama.com) — local model serving
- [Qwen2.5-VL](https://huggingface.co/Qwen/Qwen2.5-VL-7B-Instruct) — open-source vision-language model by Alibaba
- pandas — table editing
- Python 3.9+

---

## 📄 License

MIT
