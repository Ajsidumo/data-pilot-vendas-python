# Validação

Verificação realizada em 14/12/2026.

- 30 testes passaram, incluindo a execução dos dois menus no AppTest do Streamlit e a alteração de categoria.
- O ficheiro de demonstração tem 482 linhas; a limpeza remove 2 duplicados e conserva 480 pedidos.
- A leitura do CSV limpo devolveu as mesmas métricas que a preparação do ficheiro original.
- Sem filtros: receita de 140 126,18 €, 403 pedidos concluídos, valor médio por pedido de 347,71 €, 131 clientes com compras concluídas, cancelamento de 10,21% e receita média por cliente de 1 069,67 €.
- A primeira consulta exige uma chamada de ferramenta. Se uma chamada acrescentar categorias ou datas não pedidas, o Python rejeita-a e pede correcção, até três tentativas.
- A regressão reproduz exactamente a falha relatada: uma pergunta geral com categoria Casa e datas de 2024 inventadas pelo modelo. Esses filtros são rejeitados; uma chamada posterior com {} devolve a receita completa.
- As respostas finais são formatadas pelo Python, a partir das ferramentas validadas. Não se apresenta a frase livre do modelo como resultado do cálculo.
- Os testes da API usam respostas simuladas, não uma chave real. As seis consultas principais foram posteriormente confirmadas pelo utilizador na execução local com o OpenRouter.

A selecção da métrica continua a depender do modelo. Confirme a ferramenta e os filtros apresentados na conversa.

Foram incluídos nove recortes reais enviados pelo utilizador: indicadores do painel, receita mensal, cidades e as seis consultas principais. Estão em `docs/imagens` e são apresentadas no README. O AppTest não substitui a revisão visual no navegador.

As versões usadas na preparação e os resultados calculados estão em `resultados_verificados.json`.
