# Zippto Night Owl: are late-night orders making or losing money?

**Live dashboard:** https://zippto-night-owl-j86ruqdpb4p5fnp8vf76ly.streamlit.app  
**Report (CFO memo on page 1):** [outputs/report.pdf](outputs/report.pdf)  
**Answers and queries:** [outputs/answer_table.md](outputs/answer_table.md)

## Result
Since launch, a night order (00:00-04:00 IST) loses ₹21.52, while a day order earns ₹97.17.
Free delivery raised night orders per user by 14.9%, but the weekly lift fell to about zero by week 8.

**Recommendation:** charge ₹25 at night in Bengaluru and Mumbai, and test fewer night stores in Gurugram and Hyderabad, closing nights there if that fails. The ₹25 city figures are estimates, not a tested result.

## Tech stack
- **DuckDB SQL**: cleaning and the 12 business questions
- **Python (pandas, NumPy, SciPy)**: unit economics and experiment analysis
- **Streamlit and Plotly**: dashboard, with a keyword-based "Ask the data" tab (no language model)
- **Matplotlib and ReportLab**: report

## Project architecture
```
zippto-night-owl/
├── sql/
│   ├── 01_clean.sql          # cleaning and margin build-up
│   └── 02_questions.sql      # the 12 questions
├── dashboard/
│   ├── app.py                # Streamlit app
│   ├── ask.py                # "Ask the data" question matching
│   ├── orders.parquet
│   ├── users.parquet
│   └── requirements.txt
├── outputs/                  # report, memo, answer table, result files
├── run.py                    # cleaning + 12 answers
├── analysis.py               # economics, experiment, bonus
├── export.py                 # dashboard data, fee scenario
├── check.py                  # independent recheck
├── make_pdfs.py              # report and memo
├── AI_JUDGMENT.md
├── requirements.txt
└── README.md
```

## How it works
1. **Clean:** convert UTC timestamps to IST, remove duplicates and test orders, standardise city names and attach refunds to their orders (340,249 raw rows to 316,981 delivered orders).
2. **Cost:** margin = 22% × (GMV − discount) + delivery fee − rider − packaging − night store cost.
3. **Test:** compare free delivery with the ₹25 control group, with confidence intervals and a week-by-week check.
4. **Show:** filter and drill down in the dashboard.

## Run it
Unzip the dataset into `data/`, then:

```
pip install -r requirements.txt
python run.py
python analysis.py
python export.py
python check.py
python make_pdfs.py
streamlit run dashboard/app.py
```
