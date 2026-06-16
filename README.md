# 🎯 Voice of Customer AI

> Paste customer reviews. Get instant AI-powered insight — themes, pain points, feature requests, and a PDF report — in seconds.

![Python](https://img.shields.io/badge/Python-3.10%2B-blue?logo=python)
![Streamlit](https://img.shields.io/badge/Streamlit-1.35%2B-red?logo=streamlit)
![OpenRouter](https://img.shields.io/badge/API-OpenRouter-purple)
![License](https://img.shields.io/badge/License-MIT-green)

---

## What it does

Voice of Customer AI takes raw customer feedback (CSV or pasted text) and runs it through an LLM to surface:

- **Sentiment breakdown** — positive / negative / neutral at a glance
- **Top themes** — what customers keep talking about, ranked by frequency
- **Pain points** — specific friction areas, prioritized by severity
- **Feature requests** — what customers actually want built next
- **Executive summary** — one-paragraph synthesis ready to paste into a stakeholder update
- **PDF report** — download a formatted report of the full analysis

---

## Screenshots

<img width="1710" height="991" alt="Screenshot 2026-06-16 at 3 23 52 PM" src="https://github.com/user-attachments/assets/f217575c-c5ff-4c75-a134-65c7b79317ff" />
<img width="1710" height="991" alt="Screenshot 2026-06-16 at 3 24 28 PM" src="https://github.com/user-attachments/assets/e19d606d-6bac-4836-8671-1f518ed246bb" />
<img width="1710" height="991" alt="Screenshot 2026-06-16 at 3 24 38 PM" src="https://github.com/user-attachments/assets/a2db1313-ee10-4a13-8b1b-0e652258c482" />
<img width="1710" height="991" alt="Screenshot 2026-06-16 at 3 24 46 PM" src="https://github.com/user-attachments/assets/81523747-f2a7-4d12-ab03-a574bfa3bce1" />
<img width="1710" height="991" alt="Screenshot 2026-06-16 at 3 24 55 PM" src="https://github.com/user-attachments/assets/d7871437-30c3-42b2-8a2d-0c525f78fc9b" />

---

## Quickstart

### 1. Clone

```bash
git clone https://github.com/kiranmai-codes/voc-ai.git
cd voc-ai
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Add your OpenRouter API key

Create a `.env` file in the project root:

```bash
echo 'OPENROUTER_API_KEY=sk-or-v1-your-key-here' > .env
```

Or for Streamlit Cloud deployment, add it under **App Settings → Secrets**:

```toml
OPENROUTER_API_KEY = "sk-or-v1-your-key-here"
```

> ⚠️ Never commit `.env` or `secrets.toml` — both are git-ignored.

### 4. Run

```bash
streamlit run app.py
```

Open [http://localhost:8501](http://localhost:8501).

---

## Deploy to Streamlit Community Cloud (free)

1. Push this repo to GitHub
2. Go to [share.streamlit.io](https://share.streamlit.io) → **New app** → select this repo
3. Add your `OPENROUTER_API_KEY` under **Advanced settings → Secrets**
4. Click **Deploy**

---

## Project structure

```
voc-ai/
├── app.py              # Main Streamlit app
├── requirements.txt    # Python dependencies
├── .env.example        # Environment variable template (safe to commit)
├── .gitignore
├── LICENSE
└── README.md
```

---

## Input formats

| Format | How to use |
|--------|-----------|
| CSV | Upload a file with a column containing review text |
| Plain text | Paste reviews directly, one per line |

---

## Tech stack

- **Streamlit** — UI
- **OpenRouter** — LLM API (model-agnostic; works with GPT-4o, Claude, Gemini, etc.)
- **Plotly** — sentiment and theme charts
- **fpdf2** — PDF report generation
- **python-dotenv** — local environment variable loading

---

## Contributing

PRs welcome. Ideas for improvement:

- [ ] Multi-language support
- [ ] Competitor comparison mode (two CSVs side by side)
- [ ] Slack / email report delivery
- [ ] Persistent history across sessions

---

## License

MIT — use freely, attribution appreciated.
