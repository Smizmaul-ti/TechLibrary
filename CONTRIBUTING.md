# Como contribuir

Leia antes o [Código de Conduta](CODE_OF_CONDUCT.md). Priorize contribuições pequenas, verificáveis e com fonte identificável.

## Escopo do acervo

- Aceitamos somente livros em **português** e **inglês**.
- Cada livro precisa ter o PDF no acervo. Não aceitamos itens que tenham apenas links externos.
- Confirme que a distribuição pública está autorizada. Não envie documentos privados de autorização.
- Remova dados pessoais e marcas d'água individualizadas antes de propor um PDF.
- Não modifique os PDFs.

## Correções bibliográficas

- Use a página de rosto, os créditos editoriais ou os metadados do próprio livro.
- Informe o campo corrigido e a evidência usada.
- Não complete dados ausentes por suposição. Campos sem confirmação ficam vazios.

## Edição oficial (`official_url`)

- Campo opcional. Use somente a página oficial da editora ou do autor para a **mesma obra e edição**.
- Não use links de afiliados, varejistas, parâmetros de rastreio, preços ou publicidade.
- Sem fonte confiável, omita o campo.

## Descrições

Uma frase objetiva, em português, baseada no conteúdo do livro (sumário, prefácio ou capa). Sem adjetivos promocionais.

## Validação local

```bash
python3 scripts/generate_readme.py          # regenera o README.md
python3 scripts/generate_readme.py --check  # confirma que o README está sincronizado
python3 -m json.tool catalog/books.json >/dev/null
```

Não edite o `README.md` manualmente: ele é gerado a partir de `catalog/books.json` e `catalog/distribution.json`.
