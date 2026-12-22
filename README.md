# Voice_First-Field-Sales-and-Support-Logger

VoiceSales Logger is a Python-powered web application designed to simplify field sales operations. It brings voice logs, customer records, visit history, and activity tracking together in one interactive workspace.

## ✨ Key Features

- 🎙️ **Voice Logging** — Capture sales visit information through voice logs.
- 📊 **Interactive Dashboard** — View sales activity and visit summaries.
- 👥 **Customer Directory** — Manage customer information centrally.
- 📅 **Visit History** — Review previous customer visits.
- 🔍 **Fuzzy Matching** — Identify similar customer names.
- ✅ **Data Validation** — Validate structured records using Pydantic.
- 📋 **Audit History** — Review recorded changes and business activities.
- 📥 **CSV Export** — Download audit reports for further analysis.

## 🛠️ Tech Stack

| Technology | Purpose |
|---|---|
| Python | Core application logic |
| Streamlit | Interactive web interface |
| Pydantic | Data modeling and validation |
| RapidFuzz | Approximate customer name matching |
| SQLite | Persistent audit storage |
| Pandas | Data processing and reporting |
| CSS | Custom interface styling |

## 🏗️ System Architecture

```mermaid
flowchart TD
    A["🎙️ Sales Representative"] --> B["📱 Streamlit Interface"]

    B --> C["🎤 Voice Log"]
    B --> D["👥 Customer Directory"]
    B --> E["📅 Visit History"]
    B --> F["📊 Dashboard"]

    C --> G["✅ Pydantic Validation"]
    G --> H["🔍 RapidFuzz Matching"]
    H --> I["💾 Business Records"]
    D --> I
    I --> E
    I --> J["📋 Audit Logger"]
    J --> K[("SQLite Audit Database")]
    K --> L["📈 Audit Reports"]
    I --> F
```

## 🔄 How It Works

1. A sales representative enters a voice log.
2. Pydantic validates the structured visit information.
3. RapidFuzz helps identify matching customer names.
4. Visit information is saved for future reference.
5. Audit logging records configured business changes.
6. Users review activity through dashboards and reports.

## 📂 Project Structure

```text
VoiceSales-Logger/
│
├── app.py
├── audit.py
├── audit.db
│
├── assets/
│   └── styles.css
│
├── pages/
│   ├── 1_Dashboard.py
│   ├── 2_New_Voice_Log.py
│   ├── 3_Visit_History.py
│   └── 4_Customer_Directory.py
│
├── .streamlit/
│   └── config.toml
│
└── README.md
```

## 🚀 Getting Started

### 1. Clone the repository

```bash
git clone <repository-url>
cd VoiceSales-Logger
```

### 2. Install dependencies

```bash
pip install streamlit pandas pydantic rapidfuzz
```

### 3. Run the application

```bash
streamlit run app.py
```

## 💡 What Makes It Interesting?

**Smart customer matching**  
RapidFuzz helps identify similar customer names, reducing the chance of duplicate records.

**Structured data**  
Pydantic helps keep customer and visit information consistent.

**Modular architecture**  
Separate pages make the application easier to maintain and extend.

**Activity visibility**  
The audit module provides a searchable history of recorded business changes.

## 🎯 Project Objective

To help field sales teams spend less time maintaining records and more time engaging with customers.

---

