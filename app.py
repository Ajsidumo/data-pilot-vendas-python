import hashlib
import os
from dotenv import load_dotenv
import pandas as pd
import plotly.express as px
import streamlit as st
from src.data import ROOT, load_raw
from src import metrics
from src.agent import answer, AgentError

load_dotenv(ROOT/'.env')
st.set_page_config(page_title='Data Pilot | Vendas', page_icon='📊', layout='wide')
st.title('Data Pilot')
st.caption('As vendas à vista. As respostas nos dados.')

with st.sidebar:
    st.header('A sua análise')
    menu=st.radio('Menu', ['Painel de vendas','Conversar com os dados'])
    upload=st.file_uploader('Usar outro CSV',type=['csv'],help='Uma linha por pedido. Consulte o formato no README.')
try:
    df,report=load_raw(upload)
except (ValueError, pd.errors.ParserError, UnicodeDecodeError) as exc:
    st.error(str(exc));st.stop()
if df.empty:
    st.info('O ficheiro não contém pedidos.');st.stop()
with st.sidebar:
    category=st.selectbox('Categoria',['Todas']+sorted(df['category'].unique().tolist()))
    period=st.date_input('Período',(df['order_date'].min().date(),df['order_date'].max().date()))
    if not isinstance(period,tuple) or len(period)!=2:
        st.info('Escolha o início e o fim do período.');st.stop()
    start,end=period
    scope=metrics.select(df,None if category=='Todas' else category,str(start),str(end))
    st.caption('Dados fictícios de demonstração.' if upload is None else 'A analisar o ficheiro carregado.')
    st.caption(f"{report['duplicados_removidos']} duplicados removidos na preparação.")

fingerprint=hashlib.sha256(df.to_csv(index=False).encode()).hexdigest()
context=(fingerprint,category,str(start),str(end))
if st.session_state.get('context')!=context:
    st.session_state.context=context
    st.session_state.chat=[]

if menu=='Painel de vendas':
    st.subheader('Como estão as vendas?')
    st.write(f'{start:%d/%m/%Y} a {end:%d/%m/%Y} · {category}')
    values=metrics.summary(scope)
    cols=st.columns(3)
    for i,(name,value) in enumerate(values.items()):
        decimals=0 if name in ('pedidos','clientes_unicos') else 2
        cols[i%3].metric(metrics.METRICS[name],metrics.number(value,decimals))
    if scope.empty: st.info('Não há pedidos para estes filtros.')
    monthly=metrics.monthly(scope)
    st.plotly_chart(px.bar(monthly,x='mes',y='receita',color_discrete_sequence=['#167C80'],
        title='Receita por mês',labels={'mes':'Mês','receita':'Receita (€)'}),width='stretch')
    top=pd.DataFrame(metrics.cities(scope))
    if not top.empty:
        st.plotly_chart(px.bar(top,x='receita',y='cidade',orientation='h',
          color_discrete_sequence=['#315F86'],title='As cinco cidades com maior receita',
          labels={'receita':'Receita (€)','cidade':'Cidade'}).update_layout(yaxis={'autorange':'reversed'}),width='stretch')
    st.caption('Receitas, pedidos e clientes: apenas pedidos concluídos. Cancelamento: cancelados / total de pedidos, incluindo pendentes.')
    st.download_button('Descarregar os dados filtrados',scope.to_csv(index=False,sep=';',decimal=',',date_format='%Y-%m-%d').encode('utf-8-sig'),
                       'vendas_filtradas.csv','text/csv')
    with st.expander('Ver os dados e a preparação'):
        st.json(report);st.dataframe(scope,hide_index=True)
else:
    st.subheader('O que quer saber sobre as vendas?')
    st.caption('Esta conversa usa os mesmos filtros do painel. Cada pergunta é independente; indique o período ou a categoria quando necessário.')
    st.write('Pode perguntar: «Qual é a receita total?» ou «Quais são as cinco cidades com maior receita?»')
    if not os.getenv('OPENROUTER_API_KEY','').strip():
        st.info('Para conversar, copie .env.example para .env, preencha a chave do OpenRouter e reinicie a aplicação. O painel já funciona sem chave.')
    if st.button('Limpar conversa'):
        st.session_state.chat=[];st.rerun()
    for entry in st.session_state.chat:
        with st.chat_message(entry['role']):
            st.write(entry['text'])
            for result in entry.get('trace',[]):
                st.caption('Calculado em Python · '+result['ferramenta'])
                st.json(result)
    question=st.chat_input('Escreva a sua pergunta sobre as vendas',disabled=not bool(os.getenv('OPENROUTER_API_KEY','').strip()))
    if question:
        st.session_state.chat.append({'role':'user','text':question})
        with st.chat_message('user'): st.write(question)
        with st.chat_message('assistant'):
            try:
                with st.spinner('A consultar os dados…'): text,trace=answer(scope,question)
                st.write(text)
                for result in trace:
                    st.caption('Calculado em Python · '+result['ferramenta']);st.json(result)
                st.session_state.chat.append({'role':'assistant','text':text,'trace':trace})
            except AgentError as exc:
                st.warning(str(exc))
                st.session_state.chat.append({'role':'assistant','text':str(exc)})
