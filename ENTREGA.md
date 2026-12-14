# Publicar e entregar

1. Extraia o ZIP e abra a pasta do projecto.
2. Inicie o painel e confirme os valores.
3. Configure a sua chave no `.env` e faça uma pergunta à conversa.
4. Compare a resposta e os resultados das ferramentas com os cartões do painel, usando os mesmos filtros.
5. Tire uma captura do painel e outra de uma conversa real. Não inclua a chave nas imagens.
6. Crie um repositório público chamado `data-pilot-vendas-python` na sua conta do GitHub.
7. Carregue o conteúdo da pasta do projecto. Inclua `.env.example` e `.gitignore`; exclua `.env`, `.venv` e caches.
8. Confirme que o README é apresentado e que os ficheiros referidos existem.
9. Envie à DIO o endereço do repositório, por exemplo `https://github.com/SEU-UTILIZADOR/data-pilot-vendas-python`.

O ZIP não publica o projecto nem o submete na DIO. A configuração da chave e a publicação têm de ser feitas na sua conta.

Se usar Git no terminal, depois de criar um repositório vazio:

```bash
git init
git add .
git status
# Antes do commit, confirme que o .env não aparece na lista.
git commit -m "Adicionar painel de vendas e consulta por ferramentas"
git branch -M main
git remote add origin https://github.com/SEU-UTILIZADOR/data-pilot-vendas-python.git
git push -u origin main
```

Substitua `SEU-UTILIZADOR` pelo seu nome no GitHub. Leia os módulos e experimente alterar uma métrica antes da entrega, para conseguir explicar as escolhas e os cálculos.
