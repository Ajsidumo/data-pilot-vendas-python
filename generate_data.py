"""Dados inteiramente fictícios. Executar na raiz: python scripts/generate_data.py."""
import csv
import random
from datetime import date, timedelta
from pathlib import Path

rng=random.Random(2026)
root=Path(__file__).resolve().parents[1]
rows=[]
for i in range(1,481):
    rows.append({'order_id':f'P{i:04}', 'order_date':str(date(2026,1,1)+timedelta(days=rng.randrange(334))),
        'customer_id':f'C{rng.randrange(1,141):03}',
        'category':rng.choice(['Tecnologia','Casa','Desporto','Livros']),
        'city':rng.choice(['Braga','Guimarães','Porto','Lisboa','Coimbra','Faro','Maputo']),
        'quantity':rng.randrange(1,5), 'unit_price':f'{rng.randrange(500,25001)/100:.2f}',
        'status':rng.choices(['Completed','Cancelled','Pending'],weights=[80,13,7])[0]})
rows.extend([dict(rows[0]),dict(rows[7])])
with (root/'data/sales.csv').open('w',newline='',encoding='utf-8') as f:
    writer=csv.DictWriter(f,fieldnames=rows[0]);writer.writeheader();writer.writerows(rows)
print('sales.csv criado: 480 pedidos fictícios e 2 linhas duplicadas.')
