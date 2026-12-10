# Personnel — aplicativo de RH fictício (frontend)

Páginas estáticas, geradas a partir de templates em uma pasta por idioma, que
se comunicam com um backend FastAPI por meio de `fetch`.

## Como as páginas são geradas

`public/en/` e `public/pt-BR/` são **arquivos gerados**. Não edite arquivos
diretamente nessas pastas — suas alterações serão sobrescritas silenciosamente
na próxima execução do processo de build.

A fonte original do conteúdo é:

```
templates/            um template por página (o texto provisório em inglês
  partials/            não importa — somente as chaves {{ }} são relevantes)
    header.html         barra superior compartilhada, incluída via {{> header}}
  index.html
  employees.html
  departments.html

locales/
  en.json              textos traduzíveis usados pelos templates, em inglês
  pt-BR.json           mesmas chaves, em português brasileiro

build.js               lê templates/ + locales/ e grava public/en/ + public/pt-BR/

public/                arquivos servidos (arquivos compartilhados + pastas geradas por idioma)
```

Para servir o resultado, use um servidor estático de verdade (não `file://`):

```
node build.js
cd public
python3 -m http.server 8000
```

## Dependência do backend

Todas as páginas buscam dados em tempo real. O endereço do backend é definido
**em um único lugar**, em `common.js`:

```js
const API_BASE_URL = "http://localhost:4545";
```

| Página | Chamadas |
|---|---|
| Início | `GET /employees` (quantidade de funcionários ativos), `GET /departments` |
| Funcionários | `POST /employees/search`, `GET /employee/{id}`, `GET /departments` |
| Departamentos | `GET /departments/overview`, `GET /department/{id}?as_of=YYYY-MM-DD` |

Observações:

- O backend deve permitir CORS a partir da origem usada para servir os arquivos
  estáticos (por exemplo, `http://localhost:8000`), incluindo `POST` e o
  cabeçalho `Content-Type`, pois a página Funcionários envia JSON.
- A janela de métricas do departamento carrega o **Plotly.js** pela CDN do
  jsDelivr (a URL fixada em `PLOTLY_URL` no arquivo
  `templates/departments.html`) na primeira vez que um departamento é aberto.
  Portanto, é necessário ter acesso à internet. Se o carregamento falhar, os
  cartões de resumo e a tabela de dados continuarão funcionando.

## Onde ficam os textos

Nem todas as strings ficam nos arquivos JSON de idiomas. Consulte esta tabela
antes de concluir que uma tradução está "faltando".

| Conteúdo | Localização |
|---|---|
| Títulos das páginas, navegação, botões, barra de ferramentas e rótulos do painel de filtros, descrições e dica "Indisponível na versão de demonstração" | `locales/*.json`, usados como `{{ key }}` nos templates |
| Textos renderizados por JavaScript (cabeçalhos de tabelas, paginação, janelas de diálogo, mensagens de erro e rótulos de gráficos) | Objeto `STRINGS` em linha em `employees.html` / `departments.html` |
| Cargos e nomes de departamentos (armazenados em inglês no banco de dados) | `VALUE_NAMES` em `names.js` |
| Saudação da página inicial | `GREETINGS` em `home.js` |
| Rótulos do seletor de tema | `TOGGLE_LABELS` em `theme.js` |

Qualquer item ausente de `names.js` será exibido no inglês original. Assim, um
novo cargo ou departamento não compromete a página: o texto simplesmente
permanece sem tradução.

## Como fazer alterações

**Alterar uma tradução** (redação, correção de erro de digitação etc.)
→ encontre a string usando a tabela acima e edite-a. Depois, execute o build
novamente se o texto estiver em `locales/` ou `templates/` (alterações nos
arquivos `.js` comuns não exigem novo build).

**Alterar a estrutura ou a marcação de uma página** (adicionar um botão, uma
nova seção etc.)
→ edite o arquivo correspondente em `templates/`. Se precisar de um novo texto
estático, adicione uma chave aos **dois** arquivos JSON de idioma e use-a no
template como `{{ your.new.key }}`. Se o texto for renderizado por JavaScript,
adicione-o ao objeto `STRINGS` da página para **ambos** os idiomas.

**Alterar a barra superior ou a navegação compartilhada**
→ edite `templates/partials/header.html`. Esse arquivo é incluído em todas as
páginas por meio de `{{> header}}`.

**Alterar o endereço da API ou os utilitários compartilhados**
→ edite `common.js` (`API_BASE_URL`, `escapeHtml`, `errorMessageFrom`).

### Atenção: `{{` dentro de scripts em linha

O processo de build substitui toda ocorrência de `{{ ... }}` encontrada em um
template, **inclusive dentro de blocos `<script>`**. Não escreva duas chaves de
abertura consecutivas em JavaScript em linha (por exemplo, `{{` em literais de
objetos aninhados), pois o build tentará localizar uma chave de tradução e
falhará. Coloque um espaço ou uma quebra de linha entre as chaves.

## Adicionar um novo idioma (por exemplo, espanhol)

1. Crie `locales/es.json` com a mesma estrutura de `en.json`, totalmente
   traduzido. Ao executar o build, uma nova pasta `/es/` será gerada
   automaticamente.
2. Adicione um botão `ES` ao seletor de idioma em
   `templates/partials/header.html` (`data-lang-option="es"`). `lang.js` lê
   esses botões de forma genérica e não precisa ser alterado.
3. Atualize o redirecionador `index.html` na raiz para reconhecer o novo código.
   Atualmente, ele define `en` e `pt-BR` diretamente tanto na verificação do
   cookie quanto na detecção do idioma do navegador.
4. Adicione uma entrada `es` a cada tabela de strings JavaScript. Caso
   contrário, a página usará silenciosamente o inglês como alternativa:
   `STRINGS` em `employees.html` e `departments.html`, `GREETINGS` em
   `home.js` e `TOGGLE_LABELS` em `theme.js`.
5. Adicione `es` a `VALUE_NAMES` em `names.js` (opcional; caso contrário, cargos
   e nomes de departamentos sem tradução continuarão em inglês).
6. A formatação de datas e números atualmente trata tudo que não seja `pt-BR`
   como `en-US`. Atualize `numberLocale()` / `dateLocale()` e o helper de datas
   em `home.js` para que o espanhol use a formatação apropriada.

### Botões de demonstração desativados

Os botões que ainda não têm funcionalidade implementada (Adicionar funcionário,
Visualização do organograma, Adicionar departamento e Sair, na barra superior)
usam o atributo `disabled` e ficam dentro de um
`<span class="demo-unavailable" data-tooltip="{{common.demoUnavailable}}">`.
Isso exibe uma dica ao passar o mouse (acima do botão por padrão; adicione a
classe `demo-unavailable--below` para exibi-la abaixo, como ocorre na barra
superior).

O botão Sair permanece desativado embora `auth.js` ainda registre seu
manipulador de clique. Portanto, para reativá-lo futuramente, basta remover
`disabled`. A dica só aparece enquanto o botão interno estiver desativado.
Quando a funcionalidade estiver pronta, remova `disabled` (e o elemento que
envolve o botão, para manter a marcação limpa).

### Remover uma página

O build cria arquivos novos, mas nunca exclui os antigos. Depois de remover um
template, exclua também suas cópias geradas em `public/<locale>/`.

## Executar o build novamente

```
node build.js
```

ou, se preferir:

```
npm run build
```

O build falha explicitamente (informando a chave ausente e o arquivo exato) se
um template fizer referência a uma chave de tradução que não existe no JSON de
um idioma. Isso é intencional: um erro de digitação aparece imediatamente, em
vez de gerar uma string vazia em uma página publicada.

Se uma página parecer não ter mudado depois do build, force a atualização
(Ctrl/Cmd+Shift+R) — os navegadores armazenam em cache as páginas geradas e os
arquivos `.js` compartilhados.

## Arquivos compartilhados simples (fora do processo de templates)

Esses arquivos não contêm conteúdo específico de cada idioma. Por isso, ficam
diretamente em `public/` e são referenciados pelas páginas geradas usando
caminhos relativos `../`:

- `index.html` (raiz do site) — redirecionador de idioma
- `style.css` — todos os estilos, incluindo os temas claro e escuro
- `common.js` — `API_BASE_URL`, `escapeHtml`, `errorMessageFrom`
- `names.js` — traduções de cargos e nomes de departamentos
- `cookies.js`, `theme.js`, `lang.js` — utilitários de cookies, seletor de tema e seletor de idioma
- `auth.js` — login fictício provisório (ainda sem autenticação real)
- `home.js` — saudação e estatísticas em tempo real da página inicial

A ordem de carregamento dos scripts é importante nas páginas que os utilizam:
`common.js` e `names.js` devem vir antes de qualquer script em linha que chame
seus utilitários.
