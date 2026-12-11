// ---------------------------------------------
// Translations for values that come from the database in English
// (job titles, department names). Shared by every page that shows them.
//
// Locales without an entry here (i.e. "en") show the values as-is, and
// any value missing from a map also falls back to the original text.
// Relies on <html lang="..."> for the current locale.
// ---------------------------------------------
const VALUE_NAMES = {
  "pt-BR": {
    titles: {
      "Assistant Engineer": "Engenheiro Assistente",
      "Engineer": "Engenheiro",
      "Manager": "Gerente",
      "Senior Engineer": "Engenheiro Sênior",
      "Senior Staff": "Colaborador Sênior",
      "Staff": "Colaborador",
      "Technique Leader": "Líder Técnico",
    },
    departments: {
      "Finance": "Finanças",
      "Sales": "Vendas",
      "Quality Management": "Gestão da Qualidade",
      "Customer Service": "Atendimento ao Cliente",
      "Development": "Desenvolvimento",
      "Human Resources": "Recursos Humanos",
      "Research": "Pesquisa",
      "Production": "Produção",
      "Marketing": "Marketing",
    },
  },
};

function translateName(kind, name) {
  const map = (VALUE_NAMES[document.documentElement.lang] || {})[kind] || {};
  return map[name] || name;
}
