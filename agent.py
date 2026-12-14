"""Ciclo de ferramentas sem framework de agentes; lista fechada de funções."""
import copy
import json
import os
import re
import requests
from src import metrics
from src.data import normalise

FILTERS = {
 'category': {'type':'string','description':'Categoria exacta, tal como aparece no contexto.'},
 'start_date': {'type':'string','description':'Primeiro dia incluído, AAAA-MM-DD.'},
 'end_date': {'type':'string','description':'Último dia incluído, AAAA-MM-DD.'},
}
DESCRIPTIONS = {
 'receita_total':'Receita dos pedidos concluídos, em euros.',
 'pedidos':'Número de pedidos concluídos. Não conta pendentes nem cancelados.',
 'valor_medio_pedido':'Valor médio por pedido (ticket médio): receita / pedidos concluídos.',
 'clientes_unicos':'Número de clientes distintos com pedidos concluídos.',
 'taxa_cancelamento':'Percentagem de cancelados entre TODOS os pedidos no período e categoria, incluindo pendentes.',
 'receita_media_cliente':'Responde a: qual é a receita média por cliente? Receita concluída dividida pelos clientes distintos com compras concluídas. Distingue-se do valor médio por pedido.',
 'receita_mensal':'Receita concluída por mês; útil para evolução temporal.',
 'cidades_com_mais_vendas':'Cidades com maior receita concluída, ordenadas por receita.',
}
TOOLS=[]
for name, description in DESCRIPTIONS.items():
    props = dict(FILTERS)
    if name == 'cidades_com_mais_vendas':
        props['limit']={'type':'integer','minimum':1,'maximum':20,'description':'Número de cidades; por omissão, cinco.'}
    TOOLS.append({'type':'function','function':{'name':name,'description':description,
      'parameters':{'type':'object','properties':props,'additionalProperties':False}}})

class AgentError(Exception):
    pass

def execute(df, name, args):
    if name not in DESCRIPTIONS: raise ValueError('Ferramenta desconhecida.')
    if not isinstance(args, dict): raise ValueError('Os argumentos devem ser um objecto JSON.')
    allowed = set(FILTERS) | ({'limit'} if name=='cidades_com_mais_vendas' else set())
    if set(args)-allowed: raise ValueError('A ferramenta recebeu parâmetros desconhecidos.')
    if any(v is None for v in args.values()): raise ValueError('Omita os filtros que não pretende usar.')
    scope = metrics.select(df, **{k:v for k,v in args.items() if k in FILTERS})
    if name == 'receita_mensal': value = metrics.monthly(scope).to_dict('records')
    elif name == 'cidades_com_mais_vendas': value = metrics.cities(scope, args.get('limit',5))
    else: value = metrics.FUNCTIONS[name](scope)
    return {'ferramenta':name, 'filtros':args, 'pedidos_no_ambito':len(scope), 'resultado':value}

def request_model(messages, tools=TOOLS, tool_choice=None):
    if tool_choice is None:
        # Primeiro consulta; só depois permite escrever a explicação.
        tool_choice = 'auto' if any(m.get('role') == 'tool' for m in messages) else 'required'
    key=os.getenv('OPENROUTER_API_KEY','').strip()
    if not key: raise AgentError('Falta a chave do OpenRouter. Preencha o ficheiro .env e reinicie a aplicação.')
    try:
        response=requests.post('https://openrouter.ai/api/v1/chat/completions',
            headers={'Authorization':f'Bearer {key}','Content-Type':'application/json','X-Title':'Data Pilot'},
            json={'model':os.getenv('OPENROUTER_MODEL','openrouter/free'), 'messages':messages,
                  'tools':tools,'tool_choice':tool_choice,'temperature':0.1,'max_tokens':1200}, timeout=(10,60))
        if response.status_code != 200:
            reason={401:'A chave não foi aceite.',402:'A conta não tem saldo ou quota disponível.',
                    429:'O limite de utilização foi atingido. Tente mais tarde.'}.get(response.status_code,
                    'O serviço não conseguiu responder. Tente novamente ou escolha outro modelo com ferramentas.')
            raise AgentError(reason)
        return response.json()['choices'][0]['message']
    except (requests.RequestException, KeyError, ValueError, IndexError) as exc:
        raise AgentError('Não foi possível obter uma resposta válida do OpenRouter. Tente novamente.') from exc

def allowed_filters(df, question):
    """Só autoriza categorias e datas que constam expressamente da pergunta."""
    question_norm = normalise(question)
    categories = [str(c) for c in df['category'].unique()
                  if re.search(r'(?<!\w)'+re.escape(normalise(c))+r'(?!\w)', question_norm)]
    dates = re.findall(r'(?<!\d)\d{4}-\d{2}-\d{2}(?!\d)', question)
    # Um ano isolado permite consultar os seus limites, sem o confundir com uma data completa.
    without_dates = re.sub(r'\d{4}-\d{2}-\d{2}', '', question)
    for year in re.findall(r'(?<!\d)(?:19|20)\d{2}(?!\d)', without_dates):
        dates.extend([year+'-01-01', year+'-12-31'])
    return {'category':categories, 'start_date':dates, 'end_date':dates}


def scoped_tools(permitted):
    tools = copy.deepcopy(TOOLS)
    for tool in tools:
        props=tool['function']['parameters']['properties']
        for name in FILTERS:
            if permitted[name]: props[name]['enum']=permitted[name]
            else: props.pop(name, None)
    return tools


def check_filters(args, permitted):
    if not isinstance(args, dict): raise ValueError('Os argumentos devem ser um objecto JSON.')
    for name in FILTERS:
        if name in args and args[name] not in permitted[name]:
            raise ValueError('Filtro não pedido pelo utilizador: '+name+'. Use apenas os filtros explícitos; na ausência deles, use {} e mantenha o âmbito do painel.')


def render_results(trace):
    """Os valores e a frase de resposta são apresentados a partir do cálculo confirmado."""
    lines=[]
    for item in trace:
        name=item['ferramenta'];value=item['resultado']
        if name in metrics.METRICS:
            decimals=0 if name in ('pedidos','clientes_unicos') else 2
            lines.append(metrics.METRICS[name]+': **'+metrics.number(value,decimals)+'**.')
        elif not value:
            lines.append('Não há resultados para os filtros indicados.')
        elif name=='receita_mensal':
            lines.append('Receita por mês:\n\n| Mês | Receita (€) |\n|---|---:|\n'+
                         '\n'.join('| '+r['mes']+' | '+metrics.number(r['receita'])+' |' for r in value))
        else:
            lines.append('Cidades com maior receita:\n\n| Cidade | Receita (€) |\n|---|---:|\n'+
                         '\n'.join('| '+r['cidade'].replace('|',' ')+' | '+metrics.number(r['receita'])+' |' for r in value))
        if item['pedidos_no_ambito']==0:
            lines.append('Não existem pedidos no âmbito consultado.')
    return '\n\n'.join(lines)


def answer(df, question, history=None, caller=None):
    permitted=allowed_filters(df,question)
    tools=scoped_tools(permitted)
    caller=caller or (lambda messages: request_model(messages,tools=tools,tool_choice='required'))
    period='sem pedidos' if df.empty else str(df['order_date'].min().date())+' a '+str(df['order_date'].max().date())
    system = ('Selecciona a ferramenta que responde à pergunta sobre vendas. '
      'Os dados já estão filtrados pelo painel. O período disponível é '+period+'. '
      'Todos os filtros das funções são OPCIONAIS. Se a pergunta não pede categoria nem datas, chama a função com {}. '
      'Nunca inventes filtros, categorias ou datas. Não peças filtros para uma pergunta geral: usa todo o âmbito do painel. '
      'Receitas e clientes dizem respeito a compras concluídas; a taxa de cancelamento usa todos os estados. '
      'Os resultados serão apresentados pelo Python. Não calcules números. '
      'Categorias disponíveis: '+json.dumps(sorted(df['category'].unique().tolist()), ensure_ascii=False))
    messages=[{'role':'system','content':system},{'role':'user','content':question}]
    for attempt in range(3):
        message=caller(messages)
        calls=message.get('tool_calls') or []
        if not calls:
            if attempt==0:
                messages.append({'role':'user','content':'Execute uma ferramenta. Sem filtros explícitos, use {}.'})
                continue
            return 'Não foi executado nenhum cálculo. Tente novamente ou seleccione outro modelo com suporte de ferramentas.', []
        if len(calls)>8: raise AgentError('O modelo pediu demasiadas ferramentas. Reformule a pergunta.')
        messages.append(message)
        trace=[]
        for call in calls:
            try:
                name=call['function']['name']
                args=json.loads(call['function']['arguments'])
                check_filters(args,permitted)
                result=execute(df,name,args)
                trace.append(result)
            except (ValueError,TypeError,KeyError) as exc:
                result={'erro':str(exc)}
            messages.append({'role':'tool','tool_call_id':call['id'],
                             'content':json.dumps(result,ensure_ascii=False)})
        if len(trace)==len(calls):
            return render_results(trace),trace
        # Não apresentar uma consulta parcial como resposta completa.
        messages.append({'role':'user','content':'Corrija as chamadas rejeitadas e execute novamente todas as funções necessárias. Não acrescente filtros que não pedi.'})
    raise AgentError('Não foi possível obter uma consulta com filtros válidos. Tente novamente.')


def numeric_tokens(text):
    """Compara valores sem confundir os separadores locais com números novos."""
    from decimal import Decimal, InvalidOperation
    tokens=set()
    pattern = r'(?<![\w])[-+]?(?:\d{1,3}(?:[ .,\u00a0\u202f]\d{3})+(?:[.,]\d+)?|\d+(?:[.,]\d+)?)'
    for match in re.finditer(pattern,text):
        value=re.sub(r'[ \u00a0\u202f]', '', match.group())
        if ',' in value and '.' in value:
            # O último separador marca as casas decimais: 140.126,18 ou 140,126.18.
            decimal=',' if value.rfind(',')>value.rfind('.') else '.'
            thousands='.' if decimal==',' else ','
            value=value.replace(thousands,'').replace(decimal,'.')
        elif re.fullmatch(r'[-+]?\d{1,3}(?:[.,]\d{3})+',value):
            value=value.replace(',','').replace('.','')
        else:
            value=value.replace(',','.')
        try: tokens.add(Decimal(value))
        except InvalidOperation: pass
    return tokens
