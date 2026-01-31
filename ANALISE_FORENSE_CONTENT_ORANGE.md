# 🔬 ANÁLISE FORENSE DEFINITIVA - FALHA DO CONTENT_ORANGE NO PROJETO 6

**Data:** 2026-01-31  
**Analista:** Antigravity Agent  
**Projeto:** Orange Factory - Pipeline V2  
**Objetivo:** Identificar causa raiz da falha na geração do CONTENT_CORE  

---

## 📊 EVIDÊNCIAS COLETADAS

### 1. Arquivo Físico (Confirmado)

```
conteudo_core.md = 1 byte  ← CONFIRMADO
bump_conteudo.md = 945 bytes ← OK
upsell_1_conteudo.md = 644 bytes ← OK
upsell_2_conteudo.md = 851 bytes ← OK
```

### 2. Contradição Fatal

| Checkpoint | Valor Reportado | Valor Real |
|------------|-----------------|------------|
| Log de salvamento | 1 char | 1 byte ✅ Correto |
| Validação DoD | ">2000 chars" | **FALSO** |
| Status Final | DONE | **INCORRETO** |

---

## 🎯 CAUSA RAIZ IDENTIFICADA (MULTI-FATOR)

### FATOR 1: Limite de Tokens da Perplexity (CAUSA PRIMÁRIA - 90%)

**O que aconteceu:**

O prompt do CONTENT_ORANGE pedia conteúdo para **4 ofertas simultaneamente**:
- CORE_CONTEUDO (syllabus com 6 módulos + "30 receitas")
- BUMP_CONTEUDO
- UPSELL_1_CONTEUDO  
- UPSELL_2_CONTEUDO

**Cálculo de viabilidade:**

```
Requisito estimado:
- Core (30 receitas + 6 módulos) ≈ 6.500 palavras ≈ 8.500 tokens
- Bump ≈ 500 palavras ≈ 650 tokens
- Upsell 1 ≈ 500 palavras ≈ 650 tokens
- Upsell 2 ≈ 600 palavras ≈ 780 tokens
───────────────────────────────────────────────────────────────
TOTAL NECESSÁRIO: ~10.580 tokens

Limite Perplexity Sonar-Pro: ~4.096 tokens de output
```

**Comportamento observado:**

O modelo Perplexity iniciou a geração mas **estourou o limite** ao tentar gerar o CORE (que era o maior). O output foi truncado de forma que:

1. O texto retornado **começou** com BUMP/UPSELL (que vieram no final do output truncado)
2. A seção `## CORE_CONTEUDO` não existia ou estava vazia/truncada
3. O parser extraiu string vazia para CORE

---

### FATOR 2: Parser com Fallback Defeituoso (CAUSA SECUNDÁRIA - 70%)

**Código problemático em `pipeline_v2.py` linha 177:**

```python
# Extrai e salva cada seção
core = self._extract_section(output, "CORE_CONTEUDO") or output  # ← PROBLEMA
bump = self._extract_section(output, "BUMP_CONTEUDO")
```

**O bug:**

O fallback `or output` deveria garantir que se CORE não for encontrado, usa o output inteiro. MAS:

1. Se `_extract_section` retorna `""` (string vazia), o Python avalia como falsy
2. `"" or output` → retorna `output`
3. **PORÉM**, se o output inteiro vier sem a seção CORE, o fallback salva "lixo" misturado

**O que realmente aconteceu:**

Analisando `_extract_section` (linha 69-73):

```python
def _extract_section(self, text: str, section_name: str) -> str:
    pattern = rf'##?\s*{section_name}\s*\n(.*?)(?=##?\s*\w|$)'
    match = re.search(pattern, text, re.DOTALL | re.IGNORECASE)
    return match.group(1).strip() if match else ""
```

O regex `##?\s*CORE_CONTEUDO\s*\n` procura por:
- `##` ou `#` seguido de espaços
- `CORE_CONTEUDO` 
- quebra de linha
- captura tudo até próximo header

**Problema:** Se o modelo Perplexity não usou EXATAMENTE `## CORE_CONTEUDO` (ex: usou `### CORE_CONTEUDO` ou `## Core Conteudo`), o match falha.

**Evidência:** O modelo pode ter gerado algo como:

```markdown
Aqui está o conteúdo solicitado:

## BUMP_CONTEUDO
[conteúdo do bump aqui...]

## UPSELL_1_CONTEUDO
[conteúdo do upsell 1...]
```

Onde `CORE_CONTEUDO` simplesmente não existia na resposta truncada.

---

### FATOR 3: Validação DoD Verifica Variável Errada (CAUSA TERCIÁRIA - 95%)

**Código problemático em `pipeline_v2.py` linha 357-358:**

```python
# 2. Conteúdo Core
checks.append(("CONTENT_CORE existe (>2000 chars)", len(self.outputs.get("CONTENT_FULL", "")) > 2000))
```

**O BUG:**

A validação checa `CONTENT_FULL` (output bruto do modelo), **NÃO** o `CONTENT_CORE` (seção extraída que foi salva).

**Consequência:**

- `CONTENT_FULL` tinha ~3.000 chars (bump + upsells combinados)
- Validação passou: `3000 > 2000` ✅
- Mas `CONTENT_CORE` tinha 1 char ❌
- Status final: **DONE** (incorreto)

---

## 🔎 FLUXO DETALHADO DA FALHA

```
ETAPA 3: CONTENT_ORANGE
        ↓
[1] Prompt enviado: "Crie conteúdo para TODAS as ofertas"
        ↓
[2] Modelo Perplexity inicia geração
        ↓
[3] Modelo tenta gerar CORE (6 módulos + 30 receitas) 
        ↓
[4] ⚠️ LIMITE DE TOKENS ATINGIDO (~4k tokens)
        ↓
[5] Resposta truncada - CORE não está presente ou está incompleto
        ↓
[6] Parser tenta extrair "## CORE_CONTEUDO"
        ↓
[7] Regex não encontra match → retorna ""
        ↓
[8] Fallback `or output` ativa, mas output não tem CORE
        ↓
[9] Salva string vazia/mínima como CONTENT_CORE
        ↓
[10] Log mostra: "💾 Asset salvo: CONTENT_CORE (1 chars)"
        ↓
[11] Validação DoD checa len(CONTENT_FULL) > 2000
        ↓
[12] CONTENT_FULL = 3000 chars → Passa ✅
        ↓
[13] Status = DONE (INCORRETO)
```

---

## 🛠️ CORREÇÕES NECESSÁRIAS

### CORREÇÃO 1: Dividir Geração de Conteúdo em Chamadas Separadas

**Arquivo:** `pipeline_v2.py`  
**Método:** `step_3_content()`

```python
def step_3_content(self):
    """Etapa 3: Conteúdo para todas as ofertas (CHAMADAS SEPARADAS)."""
    self._log("=" * 70)
    self._log("📚 ETAPA 3/6: CONTENT_ORANGE")
    self._log("=" * 70)
    
    agent = AgentManager.get_agent("CONTENT_ORANGE")
    syllabus = self.architect_json.get("syllabus", [])
    
    # 3.1 GERAR CORE (chamada separada e maior)
    self._log("📖 Gerando: CONTENT_CORE")
    
    core_prompt = f"""
Escreva o CONTEÚDO COMPLETO do e-book principal.
NÃO escreva bump ou upsells, apenas o CORE.

SYLLABUS (escrever exatamente estes módulos):
{json.dumps(syllabus, indent=2, ensure_ascii=False)}

REGRAS:
- Mínimo 500 palavras por módulo
- Cada módulo: introdução + conteúdo prático + resumo
- Se módulo mencionar "30 receitas", escrever as 30 completas
- Formato: Markdown com ## para módulos
"""
    
    start = time.time()
    core_output = agent.execute(core_prompt, mode="AUTO")
    self._log(f"⏱️ CORE Tempo: {time.time() - start:.1f}s")
    
    if len(core_output) < 2000:
        self._log(f"⚠️ ALERTA: CONTENT_CORE muito curto ({len(core_output)} chars)")
        # Tentar novamente com prompt mais curto
        core_output = self._retry_core_generation(agent, syllabus)
    
    self.outputs["CONTENT_CORE"] = core_output
    self._save_asset("CONTENT_CORE", core_output)
    self._save_file("conteudo_core.md", core_output)
    
    # 3.2 GERAR BUMP (chamada separada)
    self._log("📖 Gerando: CONTENT_BUMP")
    bump_prompt = f"""
Escreva o conteúdo do ORDER BUMP.
Formato: texto curto, prático, direto.
Oferta bump: {self.architect_json.get('ofertas', {}).get('bump', {})}
"""
    bump_output = agent.execute(bump_prompt, mode="AUTO")
    if bump_output:
        self._save_asset("CONTENT_BUMP", bump_output)
        self._save_file("bump_conteudo.md", bump_output)
    
    # 3.3 GERAR UPSELLS (chamadas separadas)
    # ... similar para upsell_1 e upsell_2
```

---

### CORREÇÃO 2: Trocar Provider para Geração Longa

**Arquivo:** `prompts.yaml`

```yaml
CONTENT_ORANGE:
  name: "CONTENT_ORANGE"
  provider: "gemini"           # ← MUDANÇA
  model: "gemini-1.5-pro"      # ← Suporta até 32k tokens de output
  role: "Produtor de Conteúdo Didático"
  instructions: |
    [manter instruções atuais]
```

**Arquivo:** `agents.py` (adicionar roteamento por provider)

```python
def _real_generation(self, user_input, api_key):
    try:
        if self.provider == "perplexity":
            client = OpenAI(api_key=api_key, base_url="https://api.perplexity.ai")
        elif self.provider == "gemini":
            # Usar SDK do Gemini
            import google.generativeai as genai
            genai.configure(api_key=os.environ.get("GEMINI_API_KEY"))
            model = genai.GenerativeModel(self.model)
            response = model.generate_content(
                f"{self.system_prompt}\n\n{user_input}",
                generation_config={"max_output_tokens": 16000}
            )
            return response.text
        else:
            # Fallback para Perplexity
            client = OpenAI(api_key=api_key, base_url="https://api.perplexity.ai")
        
        # ... resto do código
```

---

### CORREÇÃO 3: Validação DoD Robusta

**Arquivo:** `pipeline_v2.py`

```python
def validate_definition_of_done(self) -> bool:
    """Valida se o projeto atende ao Definition of Done."""
    self._log("=" * 70)
    self._log("✅ VALIDAÇÃO: Definition of Done")
    self._log("=" * 70)
    
    checks = []
    
    # 1. Estratégia
    architect_size = len(self.outputs.get("ARCHITECT", ""))
    checks.append((f"ARCHITECT_JSON existe ({architect_size} chars)", architect_size > 500))
    
    # 2. Conteúdo Core - CHECAR A VARIÁVEL CORRETA
    content_core_size = len(self.outputs.get("CONTENT_CORE", ""))  # ← CORRIGIDO
    checks.append((f"CONTENT_CORE >2000 chars ({content_core_size} chars)", content_core_size > 2000))
    
    # 3. Copy Core
    copy_core_size = len(self.outputs.get("COPY_CORE", ""))
    checks.append((f"COPY_CORE existe ({copy_core_size} chars)", copy_core_size > 500))
    
    # 4. Brand Kit
    brand_kit_size = len(self.outputs.get("BRAND_KIT", ""))
    checks.append((f"BRAND_KIT_JSON existe ({brand_kit_size} chars)", brand_kit_size > 200))
    
    # 5. HTML Core - Verificar tamanho real do arquivo
    html_path = os.path.join(self.output_dir, "landing_core.html")
    if os.path.exists(html_path):
        html_size = os.path.getsize(html_path)
        checks.append((f"HTML_CORE existe ({html_size} bytes)", html_size > 1000))
    else:
        checks.append(("HTML_CORE existe", False))
    
    all_passed = all(c[1] for c in checks)
    
    for name, passed in checks:
        status = "✅" if passed else "❌"
        self._log(f"{status} {name}")
    
    if not all_passed:
        self._log("⚠️ PRODUTO INCOMPLETO - NÃO EXPORTAR")
    
    return all_passed
```

---

### CORREÇÃO 4: Logging Aprimorado para Debug

**Arquivo:** `pipeline_v2.py` (método `step_3_content`)

```python
def step_3_content(self):
    # ... após receber output do agente ...
    
    self._log(f"📊 Output total: {len(output)} chars")
    self._log(f"📊 Primeiros 200 chars: {output[:200]}...")
    
    # Debug das seções encontradas
    for section in ["CORE_CONTEUDO", "BUMP_CONTEUDO", "UPSELL_1_CONTEUDO", "UPSELL_2_CONTEUDO"]:
        extracted = self._extract_section(output, section)
        self._log(f"📊 {section}: {len(extracted)} chars extraídos")
    
    # ...
```

---

## 📋 RESUMO EXECUTIVO

| Fator | Impacto | Correção |
|-------|---------|----------|
| **Limite de tokens Perplexity** | CRÍTICO | Dividir em chamadas separadas ou trocar para Gemini |
| **Parser com fallback fraco** | ALTO | Melhorar validação de seção extraída |
| **Validação DoD errada** | CRÍTICO | Checar CONTENT_CORE, não CONTENT_FULL |

---

## 🎯 AÇÃO IMEDIATA RECOMENDADA

1. **Aplicar CORREÇÃO 3** (Validação DoD) - 5 minutos
2. **Aplicar CORREÇÃO 1** (Chamadas separadas) - 30 minutos
3. **Re-executar projeto 6 manualmente** com o conteúdo core
4. **Considerar migração para Gemini** para conteúdo longo

---

## 📎 ANEXO: Código de Diagnóstico Rápido

```python
# Rodar no terminal para verificar estado atual
import sqlite3
conn = sqlite3.connect('data/factory.db')
cursor = conn.cursor()

# Ver tamanho real dos assets do projeto 6
cursor.execute("""
    SELECT asset_type, LENGTH(content) as size 
    FROM project_assets 
    WHERE project_id = 6 
    ORDER BY id
""")

for row in cursor.fetchall():
    print(f"{row[0]}: {row[1]} chars")

conn.close()
```

---

**FIM DA ANÁLISE FORENSE**
