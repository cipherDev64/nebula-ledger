
# 🪐 Nebula Ledger  
**A minimalist, beautiful personal finance tracker built with Streamlit.**  

Nebula Ledger helps you track income and expenses with a clean, modern UI powered by the **Inter font** and a soft-dark aesthetic. Data is stored locally in SQLite — lightweight, private, and forever yours.  

## ✨ Features
- 💾 **Local storage** — SQLite database, no cloud dependency  
- ➕ **Add, edit, delete** transactions with categories  
- 📥 **CSV import/export** for easy data portability  
- 📊 **Interactive charts** (monthly trend, category pie)  
- 🎯 **Budgets** — set monthly category limits and get alerts  
- ⚡ **Quick Add** panel in the sidebar for fast entries  
- 🎨 **Dark aesthetic UI** with glassy cards and teal/green highlights  

## 🖼️ Screenshots
*(Add screenshots after running locally: e.g. transaction table, charts, budget alerts)*  

## 🚀 Run locally
```bash
git clone https://github.com/yourusername/nebula-ledger.git
cd nebula-ledger
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
````

## 🗂️ CSV format

Your CSV should include these columns:

* `date` (YYYY-MM-DD)
* `type` (`Income` or `Expense`)
* `category` (string)
* `amount` (number)
* `description` (optional)

## 🛠️ Tech Stack

* [Streamlit](https://streamlit.io/) — front-end & interactivity
* [SQLite](https://www.sqlite.org/) — local database
* [Plotly](https://plotly.com/python/) — charts and data viz
* [Pandas](https://pandas.pydata.org/) — data manipulation

## 📜 License

MIT — free to use, share, and build on.
