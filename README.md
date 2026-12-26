# Zippto Night Owl

- Report (CFO memo on page 1): [outputs/report.pdf](outputs/report.pdf)
- CFO memo: [outputs/CFO_memo.pdf](outputs/CFO_memo.pdf)
- Answers and queries: [outputs/answer_table.md](outputs/answer_table.md)
- AI judgment: [AI_JUDGMENT.md](AI_JUDGMENT.md)
- Dashboard: ADD YOUR STREAMLIT LINK (app file: dashboard/app.py)

## Reproduce
Unzip the dataset into `data/`, then:

    pip install -r requirements.txt
    python run.py        # cleaning + 12 answers
    python analysis.py   # economics, experiment, bonus
    python export.py     # dashboard data, fee scenario
    python check.py      # independent recheck
    python make_pdfs.py
    streamlit run dashboard/app.py
