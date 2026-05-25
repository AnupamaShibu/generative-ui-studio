# ⚡ Generative UI Studio

A Streamlit application powered by OpenAI's GPT models that **dynamically generates
a user interface** from multimodal inputs — text prompts, Excel files, CSVs, images, PDFs, and Python files.

Instead of the LLM returning plain text, it outputs structured JSON that the app
renders as live Streamlit widgets: charts, tables, metric cards, forms, and more.

---

## 📁 Project Structure

```
genui_app/
├── app.py               ← Streamlit entry point, layout, CSS, sticky input bar
├── llm_client.py        ← OpenAI streaming client + UI Architect system prompt
├── input_processor.py   ← File/image upload handler with rich data profiling
├── ui_renderer.py       ← JSON component → Streamlit widget renderer
├── requirements.txt     ← Python dependencies
├── .env                 ← Your OpenAI API key (never commit this)
├── .gitignore           ← Prevents .env from being pushed to Git
└── README.md
```

---

## 🚀 Quick Start

### 1. Install dependencies

```bash
pip install -r requirements.txt
```

### 2. Add your API key

Open `.env` and paste your OpenAI key:

```env
OPENAI_API_KEY=sk-your-actual-key-here
```

### 3. Run the app

```bash
streamlit run app.py
```

The app opens at `http://localhost:8501`

---

## ⚙️ Configuration

Open `app.py` and change the model on this line:

```python
MODEL = "gpt-5.4-mini"   # ← change model here if needed
```

| Setting | File | Default |
|---------|------|---------|
| Model | `app.py` → `MODEL` | `gpt-5.4-mini` |
| API Key | `.env` → `OPENAI_API_KEY` | — |
| Max output tokens | `llm_client.py` → `max_completion_tokens` | `32768` |
| Temperature | `llm_client.py` → `temperature` | `0.1` |
| History turns | `llm_client.py` → `history[-4:]` | `4 turns` |

---

## 🎯 How It Works

```
User message (text + file content + base64 images)
        │
        ▼
┌──────────────────────────────────────────────┐
│  OpenAI API  (JSON mode enforced)            │
│  System prompt: "You are a UI Architect"     │
│  → Output ONLY valid JSON                    │
└──────────────────────────────────────────────┘
        │  streaming tokens
        ▼
 Accumulate raw JSON string
        │
        ▼
 json.loads() → component list
        │
        ▼
 ui_renderer.py dispatches each component
 to the correct Streamlit widget
```

---

## 🧩 Supported Component Types

The LLM can generate any combination of these 14 components:

| Type | Renders as |
|------|-----------|
| `heading` | Markdown header H1–H3 |
| `text` | Styled text card |
| `metric` | Single KPI card |
| `metrics_row` | Multiple KPI cards in a row |
| `bar_chart` | Plotly bar chart |
| `line_chart` | Plotly multi-series line chart |
| `pie_chart` | Plotly donut chart |
| `table` | Scrollable Pandas dataframe |
| `alert` | Info / success / warning / error banner |
| `code_block` | Syntax-highlighted code |
| `progress_bars` | Visual percentage bars |
| `image_analysis` | Summary + tags + insights panel |
| `form` | Dynamic input form |
| `divider` | Horizontal rule |

---

## 📂 Supported Input Types

| File type | How it's processed |
|-----------|-------------------|
| `.csv` | Parsed by Pandas — full profile + all rows sent |
| `.xlsx` / `.xls` | All sheets parsed — column stats + category summaries |
| `.txt` | Raw text extracted and sent |
| `.json` | Raw text extracted and sent |
| `.pdf` | Text extracted via `pypdf` |
| `.py` | Read as Python source code — wrapped in code fence |
| `.png` / `.jpg` / `.jpeg` / `.webp` | Base64 encoded → OpenAI vision |

---

## 🧠 Excel / CSV Accuracy

Each uploaded spreadsheet is profiled before sending to the LLM:

- **Column types** detected (numeric, datetime, text/category)
- **Stats computed** per column: min, max, mean, sum
- **All categories listed** with counts and percentages — no truncation
- **All rows sent** — no row limit (safe with gpt-5.4-mini's 400k context window)

This ensures charts and metrics use real data values, not approximations.

---

## 🎨 UI Features

- **Sticky input bar** — prompt box and upload button stay pinned at the bottom
- **Auto-clear** — text box clears automatically after each submission
- **Live JSON preview** — streams the raw JSON as it arrives
- **Session history** — last 4 conversation turns sent for context
- **Clear Session** button — resets history and dashboard

---

## 🔒 Security

- API key stored only in `.env` — never in code
- `.gitignore` prevents `.env` from being committed to Git
- Uploaded files processed in-memory — never written to disk
- File content capped at 12,000 chars before sending to the API

---

## 🧪 Example Prompts

| Prompt | Best with |
|--------|-----------|
| `"Build a complete dashboard from this data"` | Excel / CSV upload |
| `"Show all categories as a pie chart"` | Excel / CSV upload |
| `"Analyse this image and extract insights"` | Image upload |
| `"Explain what this Python code does"` | `.py` upload |
| `"Find bugs in this code"` | `.py` upload |
| `"Compare Python vs JavaScript vs Go by salary and demand"` | No file needed |
| `"Create a user registration form"` | No file needed |
| `"Show monthly revenue trends as a line chart"` | Excel / CSV upload |
| `"Summarise this document"` | PDF / TXT upload |
