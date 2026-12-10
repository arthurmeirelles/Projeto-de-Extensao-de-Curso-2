# Aplicativo de RH em base de dados fictícia

Projeto de Extensão de Curso: uma ferramenta de RH com frontend estático,
preparado para internacionalização, e backend em Python com FastAPI. O
frontend consome a API para exibir informações de funcionários e departamentos
armazenadas em PostgreSQL.

## Estrutura do projeto

```
personnel-app/
  frontend/     Interface estática — páginas, estilos, JavaScript no cliente
                e processo de build das traduções.
                Consulte frontend/README.md para entender o fluxo de templates
                e arquivos JSON de idioma.

  backend/      API FastAPI — endpoints de consulta de funcionários e
                departamentos, acesso assíncrono ao PostgreSQL e testes.
                Consulte backend/README.md para instalação, configuração,
                endpoints e detalhes de implementação.
```

## Pré-requisitos

- Node.js e Python 3.11 ou superior.
- PostgreSQL com o banco de dados de exemplo de funcionários configurado.
  As instruções para obter e carregar o dataset estão em `backend/README.md`.

## Como executar

O frontend e o backend são processos separados. Inicie e configure o backend
conforme as instruções em `backend/README.md`. Em seguida, em outro terminal,
inicie o frontend:

```
cd frontend
node build.js
cd public
python3 -m http.server 8000
```

Acesse `http://localhost:8000/`. Use um servidor estático de verdade em vez de
abrir os arquivos diretamente (`file://`): o redirecionamento de idioma depende
de o servidor resolver `/en/` e `/pt-BR/` para seus respectivos `index.html`.

Por padrão, o frontend consulta a API em `http://localhost:4545`. Se o backend
estiver em outro endereço, atualize `API_BASE_URL` em `frontend/common.js`.
Configure também as origens permitidas em `HR_CORS_ORIGINS` no backend para
incluir a origem do frontend (por exemplo, `http://localhost:8000`).

## Documentação

- [Frontend](frontend/README.md) — geração das páginas, traduções, integração com a API e estrutura dos arquivos.
- [Backend](backend/README.md) — requisitos, configuração do PostgreSQL, variáveis de ambiente, endpoints, testes e decisões de implementação.
