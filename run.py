"""Run cleaning and the 12 questions. Usage: python run.py (raw files in data/)."""
import duckdb, re, pathlib
con = duckdb.connect()
con.execute(pathlib.Path('sql/01_clean.sql').read_text())
md = ['# Answer table']
for block in re.split(r'(?m)^-- (?=Q\d)', pathlib.Path('sql/02_questions.sql').read_text())[1:]:
    name, q = block.split('\n', 1)
    q = q.strip().rstrip(';')
    df = con.execute(q).df()
    res = df.to_string(index=False)
    print(name, '\n' + res)
    md.append(f'\n## {name}\n\n```\n{res}\n```\n\n```sql\n{q};\n```')
pathlib.Path('outputs/answer_table.md').write_text('\n'.join(md))
for t in ['raw_orders','typed','dedup','no_test','base','fact_orders','refunds','store_nights']:
    print(t, con.execute(f'select count(*) from {t}').fetchone()[0])
print(con.execute('select sum(cost), count(*) filter (where orders=0), max(night) from store_nights').fetchall())
