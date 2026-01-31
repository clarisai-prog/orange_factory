# ORANGE FACTORY – CONTRATO ENTRE AGENTES + DEFINITION OF DONE

## 1. Visão Geral do Pipeline

Ordem de execução:
1. RESEARCH_ORANGE  → pesquisa de mercado web real
2. ARCHITECT_ORANGE → estratégia + mapa de ofertas + syllabus
3. CONTENT_ORANGE   → conteúdo interno de todas as ofertas
4. COPY_ORANGE      → copy de vendas (core, bump, upsells)
5. ART_ORANGE       → brand kit (cores, fontes, estilo)
6. DESIGNER_ORANGE  → HTML/CSS das páginas (core + upsells)

## 2. Tipos de Assets

| Asset Type | Descrição |
|------------|-----------|
| RESEARCH_JSON | Pesquisa de mercado em JSON |
| ARCHITECT_JSON | Estratégia + ofertas + syllabus |
| CONTENT_CORE | Conteúdo do produto principal |
| CONTENT_BUMP | Conteúdo do order bump |
| CONTENT_UPSELL_1 | Conteúdo do upsell 1 |
| CONTENT_UPSELL_2 | Conteúdo do upsell 2 |
| COPY_CORE | Copy da página principal |
| COPY_BUMP | Copy do bump |
| COPY_UPSELL_1 | Copy do upsell 1 |
| COPY_UPSELL_2 | Copy do upsell 2 |
| COPY_ADS | 5 anúncios |
| BRAND_KIT_JSON | Cores, fontes, estilo |
| HTML_CORE | Página de vendas principal |
| HTML_UPSELL_1 | Página upsell 1 |
| HTML_UPSELL_2 | Página upsell 2 |

## 3. Definition of Done

Um projeto só pode ter status = "DONE" quando:

### ✅ Estratégia & Mercado
- [ ] Existe ARCHITECT_JSON válido
- [ ] Campo "validacao_mercado" presente
- [ ] Campo "ofertas.core.ativo" = true

### ✅ Conteúdo Interno
- [ ] CONTENT_CORE existe (>2000 chars)
- [ ] CONTENT_BUMP (se bump.ativo = true)
- [ ] CONTENT_UPSELL_1 (se upsell_1.ativo = true)
- [ ] CONTENT_UPSELL_2 (se upsell_2.ativo = true)

### ✅ Copy
- [ ] COPY_CORE existe
- [ ] COPY_BUMP (se bump.ativo = true)
- [ ] COPY_UPSELL_1 (se upsell_1.ativo = true)
- [ ] COPY_UPSELL_2 (se upsell_2.ativo = true)
- [ ] COPY_ADS existe

### ✅ Visual / Frontend
- [ ] BRAND_KIT_JSON válido
- [ ] HTML_CORE existe
- [ ] HTML_UPSELL_1 (se upsell_1.ativo = true)
- [ ] HTML_UPSELL_2 (se upsell_2.ativo = true)

### ✅ Empacotamento
- [ ] Diretório final gerado com todos os arquivos
- [ ] produto_final.zip criado

## 4. Estrutura do Output Final

```
output/projeto_X/
├── research.json
├── estrategia.json
├── conteudo_core.md
├── bump_conteudo.md (opcional)
├── upsell_1_conteudo.md (opcional)
├── upsell_2_conteudo.md (opcional)
├── copy_core.md
├── copy_bump.md (opcional)
├── copy_upsell_1.md (opcional)
├── copy_upsell_2.md (opcional)
├── anuncios.md
├── brand_kit.json
├── landing_core.html
├── upsell_1.html (opcional)
├── upsell_2.html (opcional)
└── produto_final.zip
```

## 5. Execução

```bash
python pipeline_v2.py
```

---
Versão: 2.0 | Data: 2026-01-31
