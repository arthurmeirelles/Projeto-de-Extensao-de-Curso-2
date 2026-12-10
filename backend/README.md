# Backend de RH

Um pequeno serviço assíncrono em **FastAPI** sobre o conjunto de dados de
exemplo "employees" do MySQL clássico, adaptado para PostgreSQL. Ele oferece
endpoints de consulta de RH somente leitura para buscar funcionários, realizar
uma pesquisa avançada com filtros facetados e exibir painéis de departamentos.

---

## Funcionalidades

- **Assíncrono de ponta a ponta** — FastAPI + mecanismo assíncrono do SQLAlchemy 2.0 com `asyncpg`
- **Detalhes do funcionário** com departamentos, funções de gerência, histórico salarial e histórico de cargos
- **Pesquisa facetada de funcionários** — busca por texto livre ou prefixo do ID, seleção de funcionários ativos/ex-funcionários, filtros por departamento/cargo, intervalos de datas e salários, agrupamento, ordenação e paginação
- **Visão geral dos departamentos** — número de funcionários, salário atual total/médio e gerentes atuais por departamento
- **Métricas dos departamentos** — painel de 12 meses por departamento: orçamento (despesa salarial mensal), número de funcionários no início do mês, transferências de entrada/saída, desligamentos, contratações e promoções, considerando os últimos 4 trimestres completos
- **Validação rigorosa das requisições** — schemas do Pydantic v2 com `extra="forbid"`, verificações de intervalos e opções de ordenação/agrupamento restritas por enumerações
- **Inicialização com falha imediata** — verifica a conexão com o banco de dados antes de aceitar requisições
- **Respostas de erro consistentes** — falhas internas retornam `{"detail": "Internal server error"}`, enquanto os detalhes completos são registrados somente nos logs do servidor

---

## Endpoints

| Método | Caminho | Descrição |
|---|---|---|
| `GET` | `/employee/{id}` | Perfil completo do funcionário (404 se não existir) |
| `GET` | `/employees` | Quantidade de funcionários ativos (`{"active_employees": N}`) |
| `POST` | `/employees/search` | Pesquisa facetada e paginada de funcionários |
| `GET` | `/departments` | Todos os departamentos (ordenados por nome) |
| `GET` | `/departments/overview` | Painel geral por departamento |
| `GET` | `/department/{id}` | Painel de 12 meses: orçamento, número de funcionários, transferências, desligamentos, contratações e promoções |

### `GET /employee/{id}`

```json
{
  "employee": {
    "id": 10001,
    "birth_date": "1953-09-02",
    "first_name": "Georgi",
    "last_name": "Facello",
    "gender": "M",
    "hire_date": "1986-06-26"
  },
  "departments": [
    { "department_id": "d001", "dept_name": "Marketing", "from_date": "1986-06-26", "to_date": "9999-01-01" }
  ],
  "manager_roles": [],
  "salaries": [
    { "amount": 60117, "from_date": "1986-06-26", "to_date": "1987-06-26" }
  ],
  "titles": [
    { "title": "Senior Engineer", "from_date": "1986-06-26", "to_date": "9999-01-01" }
  ]
}
```

### `POST /employees/search`

Corpo da requisição (todos os campos são opcionais; um objeto vazio retorna
a primeira página padrão):

```json
{
  "q": "georgi facello",
  "active": true,
  "departments": ["d001", "d005"],
  "titles": ["Senior Engineer"],
  "birth_date": { "from": "1950-01-01", "to": "1960-12-31" },
  "hire_date": { "from": "1985-01-01" },
  "salary": { "min": 80000, "max": 150000 },
  "group_by": [["department", "asc"]],
  "sort_by": "salary",
  "sort_dir": "desc",
  "page": 1,
  "rows_per_page": 50
}
```

Resposta:

```json
{
  "page": 1,
  "rows_per_page": 50,
  "total_rows": 123,
  "total_pages": 3,
  "has_next": true,
  "has_prev": false,
  "data": [
    {
      "id": 10001,
      "birth_date": "1953-09-02",
      "first_name": "Georgi",
      "last_name": "Facello",
      "hire_date": "1986-06-26",
      "title": "Senior Engineer",
      "dept_name": "Marketing",
      "salary": 88958
    }
  ]
}
```

#### Referência dos parâmetros de pesquisa

| Campo | Tipo | Padrão | Observações |
|---|---|---|---|
| `q` | string | – | Numérico ⇒ **correspondência por prefixo do `id`**; texto ⇒ dividido em dois tokens, que buscam prefixos em `first_name`/`last_name` em **qualquer ordem**. Uma única palavra corresponde ao prefixo do **sobrenome**. |
| `active` | bool | `true` | `true` = funcionários com um registro de cargo atual; `false` = ex-funcionários (sem cargo atual). Também determina se o cargo/departamento **atual** ou o **último anterior** será retornado e usado nos filtros. |
| `departments` | string[] | – | IDs dos departamentos, por exemplo, `["d001"]` |
| `titles` | string[] | – | Cargos |
| `birth_date` / `hire_date` | `{from?, to?}` | – | Inclusivos; `from` deve ser menor ou igual a `to` |
| `salary` | `{min?, max?}` | – | Comparado somente com o registro de salário **atual**; `min` deve ser menor ou igual a `max` |
| `group_by` | `[field, dir][]` | `[]` | `field` ∈ `department`, `title`; `dir` ∈ `asc`, `desc`; não permite campos duplicados |
| `sort_by` | enum | `id` | Um entre `id`, `birth_date`, `first_name`, `last_name`, `hire_date`, `salary` |
| `sort_dir` | enum | `asc` | `asc` / `desc` (valores `NULL` sempre por último) |
| `page` | int ≥ 1 | `1` | |
| `rows_per_page` | int 1–100 | `100` | |

Campos desconhecidos, valores de enum inválidos, campos duplicados em
`group_by` e intervalos invertidos são rejeitados com **422**.

### `GET /departments`

```json
[{ "id": "d001", "dept_name": "Marketing" }]
```

### `GET /departments/overview`

```json
[
  {
    "id": "d001",
    "dept_name": "Marketing",
    "employee_count": 3,
    "total_salary": 240000,
    "average_salary": 80000.0,
    "managers": [{ "id": 10001, "name": "Georgi Facello" }]
  }
]
```

- As contagens e os salários consideram as atribuições e os salários **atuais**
  (`to_date = 9999-01-01`).
- `average_salary` é `null` quando um departamento não tem funcionários atuais.

### `GET /department/{id}`

Retorna um painel de 12 meses para um departamento, cobrindo os **últimos 4
trimestres completos** anteriores ao trimestre que contém `as_of` (que, por
padrão, corresponde à data atual).

```json
{
  "department_id": "d005",
  "dept_name": "Development",
  "as_of": "2000-06-15",
  "window": { "from": "1999-04-01", "to": "2000-03-31" },
  "data": [
    { "month": "1999-04", "budget": 42563.42, "headcount": 41, "transfers_out": 2, "transfers_in": 1, "layoffs": 1, "hires": 2, "promotions": 3 },
    { "month": "1999-05", "budget": 42611.08, "headcount": 40, "transfers_out": 1, "transfers_in": 0, "layoffs": 0, "hires": 1, "promotions": 1 },
    "… mais 10 linhas, uma por mês …",
    { "month": "2000-03", "budget": 42800.91, "headcount": 40, "transfers_out": 0, "transfers_in": 0, "layoffs": 0, "hires": 0, "promotions": 0 }
  ]
}
```

- **Janela**: com `as_of = 2000-06-15` (T2 de 2000), a janela é
  `1999-04-01 … 2000-03-31` — os quatro trimestres *completos* anteriores ao
  trimestre atual. O trimestre atual é sempre excluído.
- **`data`**: exatamente 12 entradas, uma por mês, da mais antiga à mais
  recente. Meses sem atividade aparecem como linhas preenchidas com zeros.
- **`as_of`**: parâmetro de consulta opcional com data ISO
  (`?as_of=YYYY-MM-DD`). Se omitido, usa a data atual do servidor.

#### Referência dos campos mensais

| Campo | Significado |
|---|---|
| `budget` | Despesa salarial no dia de pagamento, o **5º dia do mês**: `SUM(salary.amount / 12)` para cada funcionário relevante cujo intervalo satisfaça `salary.from_date <= payday < salary.to_date`. Duas casas decimais. |
| `headcount` | Funcionários nesse departamento no **primeiro dia** do mês (`de.from_date <= M-01 AND de.to_date > M-01`). `to_date` é exclusivo. |
| `transfers_out` | Funcionários cujo `de.to_date` cai no mês **e** cujo `title.to_date` mais recente é posterior a `window_end` (ou é `NULL`) — saíram do departamento, mas continuam na empresa. |
| `transfers_in` | Funcionários que ingressaram no departamento no mês com `hire_date < de.from_date` — transferências internas ou recontratações. |
| `layoffs` | Funcionários cujo `de.to_date` cai no mês **e** cujo `title.to_date` mais recente é menor ou igual a `window_end` — saíram da empresa. |
| `hires` | Funcionários que ingressaram no departamento no mês com `hire_date == de.from_date` — novas contratações. |
| `promotions` | Promoções por aumento de nível do cargo, em que o `from_date` do *próximo* cargo cai no mês **e** o funcionário estava atribuído a **este** departamento naquela data. São contados eventos: duas promoções na janela = 2. |

`transfers_in` + `hires` abrangem todos os ingressos no departamento;
`transfers_out` + `layoffs` abrangem todas as saídas. Departamento desconhecido
→ **404**. `as_of` inválido → **422**.

#### Níveis de cargo usados para promoções

| Nível | Cargos |
|---|---|
| 1 | Assistant Engineer |
| 2 | Engineer, Staff |
| 3 | Senior Engineer, Senior Staff |
| 4 | Technique Leader |
| 5 | Manager |

Cargos sem mapeamento são tratados como nível 0 (nunca superam outro cargo).

---

## Como começar

### Pré-requisitos

- Python **3.11+**
- PostgreSQL carregado com uma das variantes do conjunto de dados de exemplo
  [bytebase/employee-sample-database](https://github.com/bytebase/employee-sample-database/tree/main/postgres).
  As três variantes compartilham o **mesmo schema** (tabelas, views, triggers,
  políticas RLS e a procedure de exemplo) — somente a quantidade de linhas muda:

  | Variante | Funcionários | Tempo aproximado de carga |
  |---|---:|---|
  | `dataset_small` | ~1.000 | segundos |
  | `dataset_large` | ~10.000 | dezenas de segundos |
  | `dataset_full` | ~300.000 | minutos |

  Esta demonstração foi desenvolvida e testada com **`dataset_large`**. O
  código não depende de uma variante específica — qualquer uma das três
  funciona —, mas os tempos mencionados na seção `/department/{id}` pressupõem
  o uso de `dataset_large`.

  O arquivo `employee.sql` de cada variante é um script principal que inclui
  outros arquivos por meio de `\i` (`load_department.sql`, `load_employee.sql`
  etc.). Portanto, clone o diretório inteiro da variante, não apenas esse
  arquivo:

  ```bash
  git clone https://github.com/bytebase/employee-sample-database.git
  cd employee-sample-database/postgres/dataset_large
  createdb employee
  psql employee < employee.sql
  ```

  O banco de dados carregado inclui:
  - **Tabelas** — `department`, `employee`, `dept_emp`, `dept_manager`, `salary`,
    `title`, `audit`
  - **Views** — `dept_emp_latest_date`, `current_dept_emp` (adaptações
    canônicas das views do MySQL)
  - **Trigger de `audit`** — `log_dml_operations()` está associado a
    `salary_log_trigger` em `salary` (`AFTER UPDATE OR DELETE`, com a
    identificação `payroll:high`). A API é somente leitura, então o trigger
    permanece inativo; porém, qualquer endpoint de escrita futuro que altere
    `salary` preencherá `audit` automaticamente.
  - **RLS em `audit`** — `SELECT` é restrito às linhas em que
    `user_name = CURRENT_USER`; inserções são permitidas para todas as roles.
  - **`simple_salary_update(emp_no, amount)`** — procedure armazenada de exemplo
    (não utilizada por este aplicativo).
  - **Índices** — `idx_employee_hire_date`, `idx_salary_amount`, além dos
    índices de PK/unique/FK. Os índices compostos recomendados para
    `/department/{id}` **não** fazem parte de nenhuma variante upstream e
    precisam ser adicionados manualmente caso você queira utilizá-los.
- O conjunto de dados canônico usa `9999-01-01` como data sentinela de término
  em aberto — essa convenção foi preservada.

### Variáveis de ambiente

Crie um arquivo `.env` na raiz do repositório (há um `.env.example` disponível):

```dotenv
HR_DB_USER=postgres
HR_DB_PASSWORD=changeme
HR_DB_HOST=localhost
HR_DB_PORT=5432
HR_DB_NAME=employee
HR_CORS_ORIGINS=["http://127.0.0.1:8000","http://localhost:8000"]
```

| Variável | Padrão | Obrigatória |
|---|---|---|
| `HR_DB_USER` | `postgres` | não |
| `HR_DB_PASSWORD` | – | **sim** (a inicialização falha sem ela) |
| `HR_DB_HOST` | `localhost` | não |
| `HR_DB_PORT` | `5432` | não |
| `HR_DB_NAME` | `employee` | não |
| `HR_CORS_ORIGINS` | `["http://127.0.0.1:8000","http://localhost:8000"]` | não (array JSON) |

Todas as configurações usam o prefixo `HR_`.

### Instalar e executar

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e .

uvicorn app.main:app --reload
```

- Documentação interativa: <http://127.0.0.1:8000/docs>
- O hook de ciclo de vida executa `SELECT 1` primeiro — o aplicativo **não
  inicia** se o banco de dados estiver inacessível.

---

## Testes

```bash
pip install -e ".[dev]"

pytest                    # testes unitários, do construtor de consultas, validação e erros (sem DB)
pytest -m integration     # requer PostgreSQL em execução com o conjunto de dados de exemplo
```

Observações:

- Os testes usam `httpx.ASGITransport`, que **não** executa o hook de ciclo de
  vida; por isso, os testes que não precisam de DB funcionam sem PostgreSQL.
- Os testes de integração são marcados como `integration`; o pool do mecanismo
  é descartado automaticamente ao final da sessão.
- `asyncio_mode = "auto"` — testes `async def` comuns funcionam sem marcadores.

---

## Estrutura do projeto

```
app/
  main.py             # fábrica do app, verificação do DB no ciclo de vida, CORS, routers
  config.py           # configurações do Pydantic (prefixo HR_, .env)
  db.py               # mecanismo assíncrono + fábrica de sessões
  dependencies.py     # SessionDep por requisição
  models.py           # modelos SQLAlchemy (schema "public")
  schemas.py          # modelos de requisição/resposta do Pydantic
  constants.py        # INFINITY_DATE = 9999-01-01
  logging_config.py
  queries/
    employees.py      # construtor de consultas de pesquisa com SQLAlchemy Core
    departments.py    # SQL puro para a visão geral; construtor Core + SQL puro para métricas
  routers/
    employees.py
    departments.py
  services/
    employees.py      # execução da pesquisa + paginação
    departments.py    # preparação da visão geral; montagem das métricas (rótulos, preenchimento com zeros, consolidação do orçamento)
tests/
  conftest.py         # cliente ASGI, encerramento do mecanismo
  test_queries.py     # verificações da estrutura SQL (sem DB)
  test_validation.py  # casos 422
  test_errors.py      # tratamento de erros 500
  test_integration.py # testes de integração
```

---

## Observações de projeto

- **Consulta de pesquisa**: é construída com SQLAlchemy Core (filtros `EXISTS`
  combináveis e subconsultas escalares correlacionadas), em vez de SQL puro.
  Somente a visão geral dos departamentos usa SQL puro, pois
  `json_agg`/`json_build_object` são bem mais claros nesse caso.
- **Semântica de `active`**: determina tanto *quais funcionários* são
  retornados quanto *qual cargo/departamento* é exibido:
  - ativo → registro com `to_date = 9999-01-01`
  - inativo → registro anterior mais recente (`to_date != 9999-01-01`,
    ordenado por `to_date DESC, from_date DESC`)
- **Contagem**: usa uma instrução `COUNT(*)` separada, com os mesmos filtros e
  CTE da consulta de dados, para que `total_rows` seja exato.
- **Segurança contra injeção**: o prefixo numérico de `q` é validado como
  dígitos ASCII antes de ser interpolado em um padrão `LIKE`; todos os demais
  filtros são parâmetros vinculados. `sort_by`/`sort_dir`/`group_by` são
  restringidos por tipos `Literal`, e somente aliases (`dept_name`, `title`,
  `salary`) são interpolados em `ORDER BY`.
- **Métricas dos departamentos**: combinam deliberadamente Core e SQL puro. A
  consulta de orçamento por dia de pagamento é construída com Core
  (`values()` + `outerjoin()`), pois representa uma estrutura simples de
  junção. As métricas mensais usam SQL puro porque funções de janela `LEAD()`,
  uma tabela de níveis de cargo baseada em `VALUES` e o fluxo de contabilização
  com várias CTEs ficam substancialmente mais claros assim. Todos os
  contadores de movimentação (`headcount`, `transfers_*`, `hires`,
  `promotions`) são calculados em conjunto — o custo cresce conforme o tamanho
  do departamento, não conforme *(tamanho do departamento × quantidade de
  meses)* — e os parâmetros vinculados ficam em uma CTE `params` `MATERIALIZED`,
  para serem avaliados uma única vez, em vez de recalculados a cada referência.
- **Pool de conexões**: tamanho 10, sem conexões excedentes, `pool_pre_ping`
  habilitado e `search_path=public` definido por conexão.
- Os endpoints são **somente leitura** e não possuem versionamento; não há
  autenticação implementada.
- **Conjunto de dados**: o banco é uma das adaptações PostgreSQL do
  `employee-sample-database` da bytebase (consulte Pré-requisitos). A tabela
  `salary` possui um trigger `AFTER UPDATE OR DELETE`
  (`salary_log_trigger`) que grava em `audit` com a identificação
  `payroll:high`. Esta API é somente leitura, portanto o trigger nunca é
  acionado; se endpoints de escrita forem adicionados futuramente e alterarem
  `salary`, uma linha de auditoria será criada automaticamente. Para ler essas
  linhas, é necessário executar `SET SESSION AUTHORIZATION` (ou `SET ROLE`)
  para o usuário que realizou a escrita, pois `audit_user_isolation` impõe
  `user_name = CURRENT_USER` nas operações `SELECT`.
