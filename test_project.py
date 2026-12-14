import json
import pandas as pd
import pytest
from src.data import clean_data, save_clean, load_clean
from src import metrics
from src.agent import answer, execute, AgentError, numeric_tokens

@pytest.fixture
def df():
    rows=[['1','2026-01-02','A','Casa','Braga','2','10.00',' Completed '],
          ['2','2026-01-30','A','Casa','Porto','1','30.00','concluído'],
          ['3','2026-02-01','B','Livros','Braga','1','90.00','Cancelled'],
          ['4','2026-02-02','C','Casa','Lisboa','1','20.00','Pending'],
          ['5','2026-03-01','D','Livros','Faro','3','0.10','Completed']]
    from src.data import REQUIRED
    raw=pd.DataFrame(rows+[rows[0]],columns=REQUIRED)
    return clean_data(raw)[0]

def test_known_totals(df):
    assert metrics.summary(df)=={'receita_total':50.30,'pedidos':3,'valor_medio_pedido':16.77,
      'clientes_unicos':2,'taxa_cancelamento':20.0,'receita_media_cliente':25.15}
    assert metrics.monthly(df)['receita'].tolist()==[50.0,0.0,0.3]
    assert metrics.cities(df,1)==[{'cidade':'Porto','receita':30.0}]

def test_filters_and_empty(df):
    out=metrics.select(df,'Casa','2026-01-02','2026-01-30')
    assert metrics.receita_total(out)==50.0
    assert metrics.pedidos(out)==2
    empty=metrics.select(df,start_date='2027-01-01')
    assert all(v==0 for v in metrics.summary(empty).values())
    with pytest.raises(ValueError): metrics.select(df,start_date='2026-03-01',end_date='2026-01-01')
    with pytest.raises(ValueError): metrics.select(df,category='Nada')

def test_roundtrip(df,tmp_path):
    path=tmp_path/'clean.csv';save_clean(df,path)
    assert ';' in path.read_text() and '0,1' in path.read_text()
    assert metrics.summary(load_clean(path))==metrics.summary(df)

def test_validation(df):
    raw=df.copy();raw.loc[0,'quantity']=0
    with pytest.raises(ValueError): clean_data(raw)
    raw=df.copy();raw['order_date']=raw['order_date'].astype(str);raw.loc[0,'order_date']='2026-99-99'
    with pytest.raises(ValueError): clean_data(raw)
    raw=df.copy();raw.loc[0,'status']='desconhecido'
    with pytest.raises(ValueError): clean_data(raw)
    raw=df.copy();raw.loc[1,'order_id']=raw.loc[0,'order_id']
    with pytest.raises(ValueError): clean_data(raw)

def test_tool_protocol(df):
    calls=[]
    def fake(messages):
        calls.append(list(messages))
        if len(calls)==1:
            return {'role':'assistant','content':None,'tool_calls':[{'id':'t1','type':'function',
              'function':{'name':'receita_total','arguments':'{}'}}]}
        assert messages[-1]['tool_call_id']=='t1'
        assert json.loads(messages[-1]['content'])['resultado']==50.3
        return {'role':'assistant','content':'A receita foi de 50,30 €.'}
    text,trace=answer(df,'Receita?',caller=fake)
    assert '50,30' in text and trace[0]['resultado']==50.3

def test_unverified_numbers(df):
    responses=iter([{'role':'assistant','tool_calls':[{'id':'t','function':{
        'name':'receita_total','arguments':'{}'}}]}, {'role':'assistant','content':'A receita foi de 999 euros.'}])
    text,trace=answer(df,'Receita?',caller=lambda _:next(responses))
    assert '999' not in text and trace[0]['resultado']==50.3
    assert numeric_tokens('1 234,50 €')==numeric_tokens('1234.50')

def test_whitelist(df):
    for name,args in [('__import__',{}),('receita_total',{'sql':'DROP'}),
                      ('cidades_com_mais_vendas',{'limit':True})]:
        with pytest.raises(ValueError): execute(df,name,args)

def test_no_tools_no_claims(df):
    text,trace=answer(df,'Receita?',caller=lambda _: {'content':'A receita é 777.'})
    assert '777' not in text and not trace

def test_api_errors(monkeypatch):
    from src.agent import request_model
    monkeypatch.delenv('OPENROUTER_API_KEY',raising=False)
    with pytest.raises(AgentError,match='Falta a chave'): request_model([])
    monkeypatch.setenv('OPENROUTER_API_KEY','chave-ficticia-de-teste')
    class Response:
        status_code=429
    monkeypatch.setattr('src.agent.requests.post',lambda *a,**k:Response())
    with pytest.raises(AgentError,match='limite'): request_model([])

def test_invalid_tool_can_be_corrected(df):
    responses=iter([
      {'role':'assistant','tool_calls':[{'id':'a','function':{'name':'exec','arguments':'{}'}}]},
      {'role':'assistant','tool_calls':[{'id':'b','function':{'name':'pedidos','arguments':'{}'}}]},
      {'role':'assistant','content':'Foram concluídos 3 pedidos.'}])
    text,trace=answer(df,'Pedidos?',caller=lambda _:next(responses))
    assert len(trace)==1 and trace[0]['resultado']==3
    assert '3' in text

def test_streamlit_menus():
    from streamlit.testing.v1 import AppTest
    from src.data import ROOT
    app=AppTest.from_file(str(ROOT/'app.py'),default_timeout=30).run()
    assert not app.exception and len(app.metric)==6
    app.selectbox[0].set_value('Casa').run()
    assert not app.exception
    app.radio[0].set_value('Conversar com os dados').run()
    assert not app.exception and len(app.chat_input)==1


@pytest.mark.parametrize('formatted', ['140 126,18', '140.126,18', '140,126.18', '140126.18', '140\u202f126,18'])
def test_localised_amounts(df, formatted):
    assert numeric_tokens(formatted)==numeric_tokens('140126.18')
    responses=iter([
      {'role':'assistant','tool_calls':[{'id':'a','function':{'name':'receita_total','arguments':'{}'}}]},
      {'role':'assistant','content':'A receita foi de '+formatted+' euros.'}])
    # O valor continua a ser rejeitado quando difere do resultado efectivo desta amostra.
    text,trace=answer(df,'Receita?',caller=lambda _:next(responses))
    assert formatted not in text

@pytest.mark.parametrize('formatted', ['50,30', '50.30', '50,300'])
def test_confirmed_localised_amounts(df, formatted):
    responses=iter([
      {'role':'assistant','tool_calls':[{'id':'a','function':{'name':'receita_total','arguments':'{}'}}]},
      {'role':'assistant','content':'A receita foi de '+formatted+' euros.'}])
    text,_=answer(df,'Receita?',caller=lambda _:next(responses))
    # A apresentação já não usa o texto do modelo: sai sempre no formato português.
    assert '50,30' in text
    assert '50,300' not in text


def test_first_request_requires_tool(monkeypatch):
    from src.agent import request_model
    monkeypatch.setenv('OPENROUTER_API_KEY','chave-ficticia-de-teste')
    payloads=[]
    class Response:
        status_code=200
        def json(self): return {'choices':[{'message':{'role':'assistant','content':'Teste'}}]}
    def post(*args,**kwargs):
        payloads.append(kwargs['json'])
        return Response()
    monkeypatch.setattr('src.agent.requests.post',post)
    request_model([{'role':'user','content':'Qual é a receita média por cliente?'}])
    assert payloads[-1]['tool_choice']=='required'
    request_model([{'role':'user','content':'Receita?'},{'role':'tool','tool_call_id':'a','content':'{}'}])
    assert payloads[-1]['tool_choice']=='auto'

def test_retry_missing_tool_then_average(df):
    responses=iter([
      {'role':'assistant','content':'Vou consultar.'},
      {'role':'assistant','tool_calls':[{'id':'a','function':{'name':'receita_media_cliente','arguments':'{}'}}]},
      {'role':'assistant','content':'A receita média por cliente é 25,15 euros.'}])
    text,trace=answer(df,'Qual é a receita média por cliente?',caller=lambda _:next(responses))
    assert trace[0]['ferramenta']=='receita_media_cliente'
    assert trace[0]['resultado']==25.15
    assert '25,15' in text


@pytest.mark.parametrize('args',[{'category':'Casa'}, {'start_date':'2024-01-01'},
                                {'end_date':'2024-12-31'}, {'category':None}])
def test_unsolicited_filters_are_rejected(df,args):
    from src.agent import allowed_filters,check_filters
    with pytest.raises(ValueError):
        check_filters(args,allowed_filters(df,'Qual é a receita total?'))


def test_reported_invented_filters_regression():
    from src.data import load_raw
    df,_=load_raw()
    count=0
    def fake(messages):
        nonlocal count
        count+=1
        if count==1:
            return {'role':'assistant','content':'Preciso de categoria e período.',
              'tool_calls':[{'id':'bad','function':{'name':'receita_total','arguments':json.dumps({
                'category':'Casa','start_date':'2024-01-01','end_date':'2024-12-31'})}}]}
        assert 'Filtro não pedido' in messages[-2]['content']
        return {'role':'assistant','content':'Preciso de filtros.',
                'tool_calls':[{'id':'ok','function':{'name':'receita_total','arguments':'{}'}}]}
    text,trace=answer(df,'Qual é a receita total?',caller=fake)
    assert '140 126,18' in text and 'Preciso' not in text
    assert trace[0]['filtros']=={} and trace[0]['pedidos_no_ambito']==480


def test_explicit_category_and_year(df):
    args={'category':'Casa','start_date':'2026-01-01','end_date':'2026-12-31'}
    response={'role':'assistant','tool_calls':[{'id':'ok','function':{
      'name':'receita_total','arguments':json.dumps(args)}}]}
    text,trace=answer(df,'Qual é a receita de Casa em 2026?',caller=lambda _:response)
    assert '50,00' in text and trace[0]['filtros']==args


def test_unrequested_dates_absent_from_schema(df):
    from src.agent import allowed_filters,scoped_tools
    tools=scoped_tools(allowed_filters(df,'Qual é a receita total?'))
    for tool in tools:
        props=tool['function']['parameters']['properties']
        assert not set(props)&{'category','start_date','end_date'}


def test_rendered_tables(df):
    from src.agent import render_results
    text=render_results([execute(df,'receita_mensal',{}),execute(df,'cidades_com_mais_vendas',{})])
    assert '| Mês |' in text and '| Cidade |' in text and '50,00' in text


def test_repeated_bad_filters_never_return_zero(df):
    response={'role':'assistant','tool_calls':[{'id':'bad','function':{
      'name':'receita_total','arguments':'{"start_date":"2024-01-01"}'}}]}
    with pytest.raises(AgentError,match='filtros válidos'):
        answer(df,'Qual é a receita total?',caller=lambda _:response)
