"""Leitura e preparação: uma linha corresponde a um pedido."""
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from pathlib import Path
import unicodedata
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
REQUIRED = ['order_id', 'order_date', 'customer_id', 'category', 'city',
            'quantity', 'unit_price', 'status']

def normalise(value):
    value = unicodedata.normalize('NFKD', str(value).strip().lower())
    return ''.join(c for c in value if not unicodedata.combining(c))

def cents(value):
    try:
        amount = Decimal(str(value).strip().replace(',', '.'))
        if not amount.is_finite() or amount < 0 or amount > Decimal('1000000000'):
            raise ValueError('Preço fora do intervalo permitido.')
        return int((amount * 100).quantize(Decimal('1'), rounding=ROUND_HALF_UP))
    except (InvalidOperation, ValueError, OverflowError) as exc:
        raise ValueError(f'Preço inválido: {value!r}. Use 12.50 ou 12,50, sem milhares.') from exc

def clean_data(raw):
    missing = set(REQUIRED) - set(raw.columns)
    if missing:
        raise ValueError('Faltam colunas: ' + ', '.join(sorted(missing)))
    df = raw[REQUIRED].copy()
    before = len(df)
    for col in REQUIRED:
        df[col] = df[col].astype('string').str.strip()
    if df.isna().any().any() or df.eq('').any().any():
        raise ValueError('Existem campos vazios. Corrija-os antes de continuar.')
    df['order_date'] = pd.to_datetime(df['order_date'], format='%Y-%m-%d', errors='coerce')
    if df['order_date'].isna().any():
        raise ValueError('Existem datas inválidas. Use AAAA-MM-DD.')
    status_map = {'completed':'concluido', 'concluido':'concluido',
                  'cancelled':'cancelado', 'canceled':'cancelado', 'cancelado':'cancelado',
                  'pending':'pendente', 'pendente':'pendente'}
    df['status'] = df['status'].map(lambda x: status_map.get(normalise(x)))
    if df['status'].isna().any():
        raise ValueError('Estado desconhecido. Use concluido, cancelado ou pendente.')
    qty = pd.to_numeric(df['quantity'], errors='coerce')
    if (qty.isna() | (qty <= 0) | (qty > 1000000) | (qty % 1 != 0)).any():
        raise ValueError('A quantidade deve ser um inteiro positivo até 1 000 000.')
    df['quantity'] = qty.astype('int64')
    df['unit_price_cents'] = df['unit_price'].map(cents)
    df['unit_price'] = df['unit_price_cents'] / 100
    # Deduplicar após normalizar; IDs repetidos com dados diferentes são ambíguos.
    df = df.drop_duplicates()
    if df['order_id'].duplicated().any():
        raise ValueError('Há IDs de pedido repetidos com dados diferentes. Este formato exige uma linha por pedido.')
    df['revenue_cents'] = df['quantity'] * df['unit_price_cents']
    df['revenue'] = df['revenue_cents'] / 100
    report = {'linhas_recebidas':before, 'duplicados_removidos':before-len(df),
              'pedidos_validos':len(df)}
    return df.sort_values(['order_date', 'order_id']).reset_index(drop=True), report

def load_raw(source=None):
    raw = pd.read_csv(source or ROOT/'data/sales.csv', dtype=str)
    return clean_data(raw)

def save_clean(df, path=None):
    path = Path(path or ROOT/'data/sales_clean.csv')
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, sep=';', decimal=',', index=False, date_format='%Y-%m-%d')

def load_clean(path=None):
    # Voltar a validar a origem das métricas em vez de confiar numa receita editada.
    raw = pd.read_csv(path or ROOT/'data/sales_clean.csv', sep=';', decimal=',',
                      dtype={'order_id':str, 'customer_id':str})
    return clean_data(raw)[0]

if __name__ == '__main__':
    df, report = load_raw()
    save_clean(df)
    print(report)
