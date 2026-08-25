"""Execute independently readable SQL scripts and persist result tables."""
from pathlib import Path
import sqlite3, pandas as pd
ROOT=Path(__file__).resolve().parents[1]
def main():
 out=ROOT/'outputs'/'sql_results'; out.mkdir(parents=True,exist_ok=True)
 with sqlite3.connect(ROOT/'data'/'olist.db') as c:
  for f in sorted((ROOT/'sql').glob('0[2-6]*_*.sql')):
   df=pd.read_sql_query(f.read_text(),c); path=out/f'{f.stem}.csv'; df.to_csv(path,index=False); print(path,df.shape)
if __name__=='__main__': main()
