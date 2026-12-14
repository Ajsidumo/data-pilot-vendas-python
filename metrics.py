"""Os valores monetários são somados em cêntimos inteiros."""
import pandas as pd

METRICS = {
 'receita_total': 'Receita total (€)',
 'pedidos': 'Pedidos concluídos',
 'valor_medio_pedido': 'Valor médio por pedido (€)',
 'clientes_unicos': 'Clientes com compras concluídas',
 'taxa_cancelamento': 'Taxa de cancelamento (%)',
 'receita_media_cliente': 'Receita média por cliente (€)',
}

def select(df, category=None, start_date=None, end_date=None):
    out = df
    if category is not None:
        if not isinstance(category, str) or category not in df['category'].unique():
            raise ValueError('Categoria desconhecida. Consulte as categorias disponíveis.')
        out = out[out['category'] == category]
    for value in (start_date, end_date):
        if value is not None:
            if not isinstance(value, str):
                raise ValueError('Use datas no formato AAAA-MM-DD.')
            try:
                pd.to_datetime(value, format='%Y-%m-%d', errors='raise')
            except (ValueError, TypeError) as exc:
                raise ValueError('Use datas no formato AAAA-MM-DD.') from exc
    if start_date and end_date and pd.Timestamp(start_date) > pd.Timestamp(end_date):
        raise ValueError('A data inicial é posterior à data final.')
    if start_date: out = out[out['order_date'] >= pd.Timestamp(start_date)]
    if end_date: out = out[out['order_date'] <= pd.Timestamp(end_date)]
    return out

def completed(df):
    return df[df['status'] == 'concluido']

def receita_total(df): return round(int(completed(df)['revenue_cents'].sum()) / 100, 2)
def pedidos(df): return int(len(completed(df)))
def valor_medio_pedido(df): return round(receita_total(df) / pedidos(df), 2) if pedidos(df) else 0.0
def clientes_unicos(df): return int(completed(df)['customer_id'].nunique())
def taxa_cancelamento(df): return round(100 * int((df['status']=='cancelado').sum()) / len(df), 2) if len(df) else 0.0
def receita_media_cliente(df): return round(receita_total(df)/clientes_unicos(df), 2) if clientes_unicos(df) else 0.0

FUNCTIONS = {name: globals()[name] for name in METRICS}

def summary(df): return {name: fn(df) for name, fn in FUNCTIONS.items()}

def monthly(df):
    out = completed(df).copy()
    if df.empty: return pd.DataFrame(columns=['mes','receita'])
    months = pd.period_range(df['order_date'].min(), df['order_date'].max(), freq='M')
    result = out.groupby(out['order_date'].dt.to_period('M'))['revenue_cents'].sum()
    result = result.reindex(months, fill_value=0)
    return pd.DataFrame({'mes': result.index.astype(str), 'receita': result.values / 100})

def cities(df, limit=5):
    if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 20:
        raise ValueError('O limite deve ser um inteiro entre 1 e 20.')
    out = completed(df).groupby('city', as_index=False)['revenue_cents'].sum()
    out = out.sort_values(['revenue_cents','city'], ascending=[False,True]).head(limit)
    return [{'cidade':r.city, 'receita':round(int(r.revenue_cents)/100,2)} for r in out.itertuples()]

def number(value, decimals=2):
    return f'{value:,.{decimals}f}'.replace(',', ' ').replace('.', ',')
