# Data Pilot — vendas e perguntas em português

Um painel para acompanhar as vendas e fazer perguntas aos dados sem procurar valores numa folha de cálculo. A aplicação calcula as métricas em Python e usa o OpenRouter para escolher as funções. O Python apresenta os resultados calculados.

Projeto preparado para o desafio **Data Pilot — Análise Inteligente de Dados com Agentes de IA**, do Santander Dados com Python e IA, na DIO. Esta é uma implementação independente do enunciado; não reproduz o repositório do formador, que não foi fornecido.

## O que pode consultar

O menu **Painel de vendas** mostra a receita, os pedidos concluídos, o valor médio por pedido, os clientes únicos, a taxa de cancelamento e a receita média por cliente. Os filtros de categoria e de datas aplicam-se aos cartões, aos gráficos e à conversa. Também pode descarregar os dados filtrados.

O menu **Conversar com os dados** aceita perguntas como:

- Qual é a receita total?
- Qual é o valor médio por pedido na categoria Casa?
- Qual é a receita média por cliente?
- Quais são as cinco cidades com maior receita?
- Qual foi a receita entre 2026-01-01 e 2026-03-31?

Cada pergunta é independente: escreva os filtros de que precisa, sem depender de uma pergunta anterior. Mudar os filtros ou o ficheiro limpa a conversa para evitar misturar resultados.

## Aplicação em funcionamento

Capturas reais da execução local com os dados fictícios do projecto.

### Painel de vendas

Os seis indicadores resumem as vendas no período seleccionado.

![Indicadores de vendas: receita, pedidos, valor médio, clientes, cancelamento e receita por cliente](docs/imagens/01-painel.png)

*O indicador de 10,21% corresponde à taxa de cancelamento.*

A receita mensal permite acompanhar a evolução das vendas. O segundo gráfico compara as cinco cidades com maior receita.

![Evolução da receita mensal entre janeiro e novembro de 2026](docs/imagens/02-receita-mensal.png)

![As cinco cidades com maior receita: Lisboa, Porto, Faro, Coimbra e Maputo](docs/imagens/03-cidades.png)

### Conversar com os dados

Cada recorte mostra uma pergunta, a resposta e a ferramenta executada em Python. Os valores coincidem com os do painel.

| Receita total | Pedidos concluídos |
|:---:|:---:|
| ![Consulta da receita total: 140 126,18 euros](docs/imagens/04-consulta-receita.png) | ![Consulta dos pedidos concluídos: 403](docs/imagens/05-consulta-pedidos.png) |
| **Valor médio por pedido** | **Clientes com compras concluídas** |
| ![Consulta do valor médio por pedido: 347,71 euros](docs/imagens/06-consulta-valor-medio.png) | ![Consulta dos clientes distintos: 131](docs/imagens/07-consulta-clientes.png) |
| **Taxa de cancelamento** | **Receita média por cliente** |
| ![Consulta da taxa de cancelamento: 10,21 por cento](docs/imagens/08-consulta-cancelamento.png) | ![Consulta da receita média por cliente: 1 069,67 euros](docs/imagens/09-consulta-receita-cliente.png) |

A receita média por cliente é a melhoria principal deste projecto. Divide a receita dos pedidos concluídos pelo número de clientes distintos com compras concluídas.

## Dados incluídos

`data/sales.csv` contém **dados fictícios**, gerados com a semente 2026. Não são vendas reais nem dados disponibilizados pela DIO. Existem 480 pedidos entre janeiro e novembro de 2026 e duas linhas repetidas para verificar a remoção de duplicados. Os identificadores de clientes também são fictícios. Os montantes são tratados em euros, incluindo nas cidades fora de Portugal; não há conversão de moeda.

A aplicação exige **uma linha por pedido**. Não use directamente um ficheiro com várias linhas de produtos por pedido: primeiro agregue-o para este formato. IDs repetidos com valores diferentes são rejeitados, porque poderiam alterar a contagem ou a receita.

| Coluna | Exemplo | Significado |
|---|---|---|
| order_id | P0001 | Identificador único do pedido |
| order_date | 2026-01-15 | Data no formato AAAA-MM-DD |
| customer_id | C001 | Identificador do cliente |
| category | Casa | Categoria do pedido |
| city | Braga | Cidade |
| quantity | 2 | Quantidade inteira positiva |
| unit_price | 12.50 | Preço unitário, sem separadores de milhares |
| status | Completed | Completed, Cancelled ou Pending; também aceita os equivalentes em português |

O ficheiro de entrada usa vírgulas como separador. Para preços com vírgula decimal, use aspas no CSV, por exemplo `"12,50"`. O ficheiro limpo usa ponto e vírgula como separador e vírgula decimal. Datas, quantidades, preços, estados e campos obrigatórios são validados. Registos inválidos provocam uma mensagem; não são eliminados silenciosamente.

Para usar os seus dados, carregue um CSV na barra lateral ou substitua `data/sales.csv`, mantendo as colunas. Só os pedidos concluídos contam para receita, pedidos, valor médio e clientes. A taxa de cancelamento é a excepção: divide os cancelados pelo total de pedidos do âmbito escolhido, incluindo pendentes. Se não houver pedidos ou clientes, os rácios são apresentados como zero. Os limites de datas são inclusivos.

## Instalar e abrir

Use Python 3.12 ou 3.13. Evite seleccionar automaticamente a versão mais recente: algumas dependências podem ainda não ter pacotes compatíveis. Extraia o ZIP antes de começar.

No Windows, abra o terminal na pasta que contém `app.py`:

```powershell
py -3.13 -m venv .venv313
.\.venv313\Scripts\python.exe -m pip install -r requirements.txt
.\.venv313\Scripts\python.exe -m streamlit run app.py
```

Também pode abrir `iniciar_windows.bat`, que cria o ambiente, instala as dependências e inicia a aplicação. A primeira execução precisa de Internet.

Em Linux ou macOS:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m streamlit run app.py
```

O Streamlit indica o endereço local no terminal, normalmente `http://localhost:8501`. Abra-o no navegador. Não execute apenas `python app.py`.

## Activar a conversa

1. Crie uma chave na [página de chaves do OpenRouter](https://openrouter.ai/keys).
2. Copie `.env.example` para `.env`, na mesma pasta de `app.py`.
3. Preencha `OPENROUTER_API_KEY` e mantenha `OPENROUTER_MODEL=openrouter/free`.
4. Reinicie o Streamlit.

No PowerShell pode copiar o exemplo com `Copy-Item .env.example .env`. O `.env` está no `.gitignore`; a chave nunca deve ir para o GitHub. O painel não precisa de uma chave.

O modelo gratuito pode demorar, atingir limites ou ficar indisponível. A aplicação apresenta o problema e permite tentar novamente. Se escolher outro modelo, confirme que suporta ferramentas e verifique o preço. As perguntas, categorias e resultados agregados das ferramentas são enviados ao OpenRouter; as linhas completas do CSV não são enviadas pelo código. Evite introduzir dados pessoais nas perguntas.

## Ferramentas da conversa

| Função | Resultado |
|---|---|
| receita_total | Soma das receitas concluídas |
| pedidos | Número de pedidos concluídos |
| valor_medio_pedido | Receita / pedidos concluídos |
| clientes_unicos | Clientes distintos com compras concluídas |
| taxa_cancelamento | Cancelados / total de pedidos × 100 |
| receita_media_cliente | Receita / clientes com compras concluídas |
| receita_mensal | Receita por mês, com zeros nos meses sem compras concluídas |
| cidades_com_mais_vendas | Cidades ordenadas por receita; aceita `limit` entre 1 e 20 |

Todas aceitam `category`, `start_date` e `end_date`, opcionais. Estes filtros restringem o âmbito do painel: uma pergunta não recupera dados que o painel já excluiu.

O modelo recebe as descrições das ferramentas, escolhe uma função e pede a execução. O Python valida o nome e os argumentos, faz o cálculo e devolve o resultado. A primeira consulta exige uma chamada de ferramenta (`tool_choice=required`); depois de executar as funções com argumentos válidos, o Python apresenta os resultados. Se uma resposta inicial chegar sem chamada, o pedido é repetido uma vez. O ciclo permite várias chamadas, com um limite de três tentativas. Não existe `eval`, execução de código do modelo ou acesso livre a funções.

Os filtros das ferramentas são limitados ao que foi escrito na pergunta. Sem categoria nem datas explícitas, a consulta usa todo o âmbito seleccionado no painel. O Python rejeita filtros acrescentados pelo modelo. Na conversa, use categorias pelo nome e datas no formato AAAA-MM-DD, ou um ano de quatro algarismos; períodos escritos de outras formas devem ser escolhidos no painel.

Depois de validar e executar as chamadas, o Python apresenta os valores no formato português, numa frase curta ou numa tabela. Não é feita uma segunda chamada para reescrever os números. Assim, a IA escolhe as ferramentas e o Python controla os filtros, os cálculos e a apresentação dos resultados. A escolha de uma ferramenta inadequada ainda é possível; confirme o nome e os argumentos que acompanham a resposta.

Se uma chamada tiver filtros inválidos, a aplicação pede ao modelo para a corrigir. Após três tentativas sem uma consulta válida, apresenta um erro, sem transformar a falha num resultado de zero.

## Melhorias incluídas

A receita média por cliente acrescenta uma leitura útil: distingue o valor médio de cada pedido do valor total médio comprado por cliente. A mesma métrica aparece no painel e está disponível na conversa.

Foram também acrescentados o gráfico das cinco cidades com maior receita, os filtros de período, a importação de outro CSV e a exportação dos dados filtrados.

## Preparação e testes

Para regenerar os dados e guardar a versão limpa:

```bash
python scripts/generate_data.py
python -m src.data
```

`data/sales_clean.csv` já está incluído. A aplicação limpa o ficheiro de entrada em memória em cada execução. O comando de preparação permite guardar o resultado; `load_clean` lê-o com os mesmos separadores e volta a validar os campos.

Para executar os testes, use o Python do ambiente virtual:

```bash
python -m pip install -r requirements-dev.txt
python -m pytest -q
```

Os testes usam um conjunto pequeno com resultados conhecidos para verificar as contas, os filtros, os duplicados, os dados inválidos, a gravação e leitura do CSV e o protocolo de chamadas de ferramentas. As respostas do OpenRouter são simuladas nestes testes: não usam uma chave nem comprovam a disponibilidade do serviço.

## Ficheiros principais

- `app.py`: painel e conversa em Streamlit.
- `src/data.py`: validação, limpeza e gravação do CSV.
- `src/metrics.py`: cálculos e filtros partilhados.
- `src/agent.py`: ferramentas e ligação ao OpenRouter.
- `scripts/generate_data.py`: geração reproduzível dos dados fictícios.
- `tests/test_project.py`: testes com valores conhecidos.
- `docs/VALIDACAO.md`: testes e confirmação das consultas na execução local.
- `docs/ENTREGA.md`: passos para publicar e entregar na DIO.

## Referências

- [Desafio na DIO](https://web.dio.me/track/santander-dados-com-python-e-ia)
- [Ferramentas no OpenRouter](https://openrouter.ai/docs/guides/features/tool-calling)
- [Modelo openrouter/free](https://openrouter.ai/docs/guides/routing/routers/free-router)
- [Conversas no Streamlit](https://docs.streamlit.io/develop/api-reference/chat)

Preparado para o portefólio de Aurélio João Sidumo.
