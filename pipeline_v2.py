"""
=============================================================================
ORANGE FACTORY - PIPELINE V2
Implementa o Contrato de Agentes com suporte a Core + Bump + Upsells
=============================================================================
"""
from src.agents import AgentManager
from src.database import run_query
from src.post_processor import clean_html_markdown, detect_contamination, BRIGADEIRO_FORBIDDEN
from src.validator import validate_syllabus_has_recipes, validate_copy_product_alignment
from src.validators.input_validator import InputValidator, ProductType
from src.quality_gates import QualityGates
import time
import os
import json
import re
import zipfile
from datetime import datetime

class PipelineV2:
    """Orquestrador do Pipeline com Definition of Done."""
    
    def __init__(self, niche: str, project_title: str):
        self.niche = niche
        self.project_title = project_title
        self.project_id = None
        self.user_id = None
        self.outputs = {}
        self.architect_json = None
        self.output_dir = None
        self.product_type = None  # Classificação do tipo de produto
        self.domain_rules = []    # Regras de domínio obrigatórias
        
    def _log(self, msg):
        """Log formatado."""
        print(f"[{datetime.now().strftime('%H:%M:%S')}] {msg}")
    
    def _save_asset(self, asset_type: str, content: str):
        """Salva asset no banco de dados."""
        run_query(
            "INSERT INTO project_assets (project_id, user_id, asset_type, content) VALUES (?, ?, ?, ?)",
            (self.project_id, self.user_id, asset_type, content),
            commit=True
        )
        self._log(f"💾 Asset salvo: {asset_type} ({len(content)} chars)")
    
    def _save_file(self, filename: str, content: str):
        """Salva arquivo no diretório de output."""
        filepath = os.path.join(self.output_dir, filename)
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)
        self._log(f"📄 Arquivo salvo: {filename}")
        return filepath
    
    def _extract_json(self, text: str) -> dict:
        """Extrai JSON de resposta do agente."""
        # Remove blocos de código markdown
        text = re.sub(r'```json\s*', '', text, flags=re.IGNORECASE)
        text = re.sub(r'```\s*', '', text)
        
        # Tenta encontrar JSON
        json_match = re.search(r'(\{.*\})', text, re.DOTALL)
        if json_match:
            try:
                return json.loads(json_match.group(1))
            except json.JSONDecodeError:
                pass
        
        # Fallback: tenta parsear o texto inteiro
        try:
            return json.loads(text.strip())
        except:
            return {"error": "JSON não parseado", "raw": text[:500]}
    
    def _extract_section(self, text: str, section_name: str) -> str:
        """Extrai uma seção específica do Markdown com múltiplos padrões."""
        # Tenta múltiplos padrões de delimitação
        patterns = [
            rf'##\s*{section_name}\s*\n(.*?)(?=##\s*\w|$)',       # ## SECTION
            rf'#\s*{section_name}\s*\n(.*?)(?=#\s*\w|$)',         # # SECTION
            rf'\*\*{section_name}\*\*\s*\n(.*?)(?=\*\*\w|$)',     # **SECTION**
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text, re.DOTALL | re.IGNORECASE)
            if match:
                content = match.group(1).strip()
                if len(content) > 100:  # Mínimo 100 chars para considerar válido
                    return content
        
        self._log(f"⚠️ Seção {section_name} não encontrada ou muito curta")
        return ""
    
    def setup(self):
        """Configura projeto e diretórios."""
        self._log("=" * 70)
        self._log("🍊 ORANGE FACTORY - PIPELINE V2 (Contrato Completo)")
        self._log(f"📦 Produto: {self.project_title}")
        self._log(f"🎯 Nicho: {self.niche}")
        self._log("=" * 70)
        
        # Verifica API Key
        if not os.environ.get("PERPLEXITY_API_KEY"):
            raise Exception("PERPLEXITY_API_KEY não configurada!")
        
        # Pega user_id
        users = run_query("SELECT id FROM users LIMIT 1")
        self.user_id = users[0]['id']
        
        # Cria projeto
        self.project_id = run_query(
            "INSERT INTO projects (user_id, title, niche, status) VALUES (?, ?, ?, ?)", 
            (self.user_id, self.project_title, self.niche, 'IN_PROGRESS'),
            commit=True
        )
        
        # Cria diretório de output
        self.output_dir = os.path.join(
            os.path.dirname(__file__), 
            'output', 
            f'projeto_{self.project_id}'
        )
        os.makedirs(self.output_dir, exist_ok=True)
        
        # Classifica tipo de produto e carrega regras de domínio
        input_validator = InputValidator()
        input_validation = input_validator.validate(self.niche)
        
        if input_validation["valid"]:
            self.product_type = input_validation["product_type"]
            self.domain_rules = input_validation["domain_rules"]
            self._log(f"🎯 Classificação: {self.product_type.value.upper()}")
            
            critical_modules = input_validator.get_critical_modules(self.product_type)
            if critical_modules:
                critical_names = [m["keyword"] for m in critical_modules]
                self._log(f"📋 Módulos obrigatórios: {', '.join(critical_names)}")
        
        self._log(f"📁 Projeto criado: ID {self.project_id}")
        self._log(f"📂 Diretório: {self.output_dir}\n")
    
    def step_1_research(self):
        """Etapa 1: Pesquisa de Mercado."""
        self._log("=" * 70)
        self._log("🔍 ETAPA 1/6: RESEARCH_ORANGE")
        self._log("=" * 70)
        
        agent = AgentManager.get_agent("RESEARCH_ORANGE")
        input_text = f"Pesquise profundamente o nicho: {self.niche}\nFoco no mercado brasileiro, concorrentes, preços e dores reais."
        
        start = time.time()
        output = agent.execute(input_text, mode="AUTO")
        self._log(f"⏱️ Tempo: {time.time() - start:.1f}s")
        
        self.outputs["RESEARCH"] = output
        self._save_asset("RESEARCH_JSON", output)
        self._save_file("research.json", output)
        
        print(f"\n{output[:800]}...\n")
    
    def step_2_architect(self):
        """Etapa 2: Estratégia + Mapa de Ofertas."""
        self._log("=" * 70)
        self._log("📐 ETAPA 2/6: ARCHITECT_ORANGE")
        self._log("=" * 70)
        
        agent = AgentManager.get_agent("ARCHITECT_ORANGE")
        input_text = f"""
Crie a estratégia completa para um produto low ticket no nicho de {self.niche}.
Inclua mapa de ofertas (core + bump + upsell_1 + upsell_2) e syllabus.

[DADOS DE PESQUISA]:
{self.outputs["RESEARCH"]}
"""
        
        start = time.time()
        output = agent.execute(input_text, mode="AUTO")
        self._log(f"⏱️ Tempo: {time.time() - start:.1f}s")
        
        self.outputs["ARCHITECT"] = output
        self.architect_json = self._extract_json(output)
        
        # Validação: syllabus tem módulo de receitas se for nicho alimentício?
        syllabus = self.architect_json.get("syllabus", [])
        validation = validate_syllabus_has_recipes(syllabus, self.niche)
        
        if validation["is_food_niche"] and not validation["has_recipes"]:
            self._log("⚠️ ALERTA: Nicho alimentício sem módulo de receitas!")
            if validation["recommendation"]:
                # Injeta módulo de receitas na posição correta (índice 3 = Módulo 4)
                new_module = validation["recommendation"]["module"]
                insert_position = min(3, len(syllabus))  # Posição 4 (após fundamentos, precificação, embalagens)
                syllabus.insert(insert_position, new_module)
                
                # Renumerar módulos
                for i, mod in enumerate(syllabus, 1):
                    mod["modulo"] = i
                
                self.architect_json["syllabus"] = syllabus
                self._log(f"✅ Módulo de receitas injetado na posição {insert_position + 1}: {new_module['titulo']}")
        
        self._save_asset("ARCHITECT_JSON", output)
        self._save_file("estrategia.json", json.dumps(self.architect_json, indent=2, ensure_ascii=False))
        
        print(f"\n{output[:800]}...\n")
    
    def step_3_content(self):
        """Etapa 3: Conteúdo para todas as ofertas (geração modular com validação)."""
        self._log("=" * 70)
        self._log("📚 ETAPA 3/6: CONTENT_ORANGE (Geração Modular + Validação)")
        self._log("=" * 70)
        
        agent = AgentManager.get_agent("CONTENT_ORANGE")
        start_total = time.time()
        
        # Obter nome do produto para contexto
        product_name = self.architect_json.get("ofertas", {}).get("core", {}).get("nome", self.niche)
        self._log(f"🎯 Produto: {product_name}")
        
        # 3.1 Gerar CORE módulo por módulo (evita estouro de tokens)
        syllabus = self.architect_json.get("syllabus", [])
        if not syllabus:
            self._log("⚠️ Syllabus não encontrado, gerando conteúdo genérico")
            syllabus = [{"modulo": 1, "titulo": "Introdução", "objetivo": "Apresentar o tema"}]
        
        all_modules = []
        for mod in syllabus:
            mod_num = mod.get("modulo", len(all_modules) + 1)
            mod_title = mod.get("titulo", f"Módulo {mod_num}")
            mod_obj = mod.get("objetivo", "")
            
            self._log(f"📝 Gerando Módulo {mod_num}: {mod_title}")
            
            # Prompt específico para módulo de RECEITAS
            if "receita" in mod_title.lower():
                prompt = f"""
CONTEXTO OBRIGATÓRIO: Este módulo é para o produto "{product_name}".
SE FOR SOBRE BRIGADEIROS: escreva APENAS receitas de brigadeiros gourmet.
PROIBIDO: receitas de pratos salgados, restaurante, risoto, costelinha.

Escreva o Módulo {mod_num}: {mod_title}
Objetivo: {mod_obj}

REGRAS PARA RECEITAS:
- Escreva 15-20 receitas completas de {self.niche}
- Cada receita deve ter: nome do sabor, ingredientes, modo de preparo, rendimento
- Sabores sugeridos: pistache, paçoca, Nutella, Oreo, frutas vermelhas, 
  maracujá, café, churros, red velvet, ninho, limão, coco, caramelo
- Linguagem simples e direta

Formato: Markdown iniciando com ## Módulo {mod_num}: {mod_title}
"""
            # Prompt específico para módulo de EMBALAGENS
            elif "embalagem" in mod_title.lower():
                prompt = f"""
CONTEXTO OBRIGATÓRIO: Este módulo é para o produto "{product_name}".
PROIBIDO: press kits, cosméticos, moda, sabonetes.

Escreva o Módulo {mod_num}: {mod_title}
Objetivo: {mod_obj}

CONTEÚDO OBRIGATÓRIO:
- Tipos de forminhas de papel (tamanhos, cores, preços R$0,10-0,50)
- Caixinhas transparentes (4, 6, 12 unidades)
- Etiquetas personalizadas
- Fornecedores reais (Embalamix, Atacadão das Embalagens)
- Custos: R$0,30-2,00 por kit de embalagem
- Como montar kits para presentes e festas

Mínimo 800 palavras. Linguagem simples e prática.

Formato: Markdown iniciando com ## Módulo {mod_num}: {mod_title}
"""
            else:
                prompt = f"""
CONTEXTO: Este módulo é para o produto "{product_name}".

Escreva APENAS o Módulo {mod_num}: {mod_title}
Objetivo: {mod_obj}

REGRAS:
- Mínimo 600 palavras
- Use headers ### para subtópicos
- Inclua exemplos práticos com números
- Linguagem simples e direta
- MANTENHA O FOCO no tema: {self.niche}

Formato: Markdown iniciando com ## Módulo {mod_num}: {mod_title}
"""
            
            start = time.time()
            module_content = agent.execute(prompt, mode="AUTO")
            self._log(f"   ⏱️ {time.time() - start:.1f}s | {len(module_content)} chars")
            
            # Validação semântica para módulos de receitas
            if "receita" in mod_title.lower():
                keywords = ["brigadeiro", "chocolate", "leite condensado", "docinho", "doce"]
                if not any(kw in module_content.lower() for kw in keywords):
                    self._log(f"   ⚠️ ALERTA: Módulo de receitas sem menções a '{self.niche}'!")
                    self._log(f"   🔄 Regenerando com contexto reforçado...")
                    prompt_retry = f"""
⚠️ ATENÇÃO: Você DEVE escrever receitas de BRIGADEIROS GOURMET.
NÃO escreva receitas de pratos salgados ou restaurante.

Produto: {product_name}

Escreva 15-20 receitas de BRIGADEIROS GOURMET com sabores:
pistache, paçoca, Nutella, Oreo, frutas vermelhas, maracujá, 
café, churros, red velvet, ninho, limão, coco, caramelo, etc.

Cada receita deve ter: ingredientes, modo de preparo, rendimento, custo/preço.
"""
                    module_content = agent.execute(prompt_retry, mode="AUTO")
            
            # Validação de contaminação semântica (detecta palavras proibidas)
            if "brigadeiro" in self.niche.lower():
                contamination = detect_contamination(module_content, BRIGADEIRO_FORBIDDEN)
                
                if len(contamination) >= 2:  # 2+ palavras proibidas = crítico
                    self._log(f"   ⚠️ Contaminação detectada: {', '.join(contamination)}")
                    self._log(f"   🔄 Regenerando módulo sem contaminação...")
                    
                    prompt += f"\n\n⚠️ PROIBIDO mencionar: {', '.join(contamination)}"
                    module_content = agent.execute(prompt, mode="AUTO")
            
            # Valida tamanho mínimo (Module Size Validation)
            if len(module_content) > 2000:
                all_modules.append(module_content)
            else:
                self._log(f"   ⚠️ Módulo {mod_num} muito curto ({len(module_content)} chars), regenerando...")
                prompt_expand = prompt + "\n\n⚠️ IMPORTANTE: O conteúdo ficou muito curto. Expanda a explicação, dê mais exemplos práticos e detalhe cada tópico. Mínimo 2000 caracteres."
                module_content = agent.execute(prompt_expand, mode="AUTO")
                all_modules.append(module_content)
            
            time.sleep(1)  # Rate limiting
        
        # Junta todos os módulos
        core = "\n\n---\n\n".join(all_modules)
        self._log(f"✅ CORE completo: {len(core)} chars ({len(syllabus)} módulos)")
        
        # 3.2 Gerar ofertas secundárias (bump, upsells) COM CONTEXTO
        self._log("📝 Gerando conteúdo secundário (bump + upsells)")
        
        ofertas = self.architect_json.get("ofertas", {})
        bump_prompt = f"""
PRODUTO: {product_name} ({self.niche})
BUMP: {ofertas.get('bump', {}).get('nome', 'Bonus')}
Formato: {ofertas.get('bump', {}).get('formato', 'PDF')}
Entregáveis: {ofertas.get('bump', {}).get('entregaveis_internos', [])}

⚠️ PROIBIDO mencionar: sabonetes, cosméticos, artesanato
✅ APENAS sobre: {self.niche}, doces, confeitaria

Crie: Descrição + exemplos práticos. Máximo 600 palavras.
"""
        bump = agent.execute(bump_prompt, mode="AUTO")
        
        upsell1_prompt = f"""
PRODUTO: {product_name} ({self.niche})
UPSELL 1: {ofertas.get('upsell_1', {}).get('nome', 'Upsell')}
Objetivo: {ofertas.get('upsell_1', {}).get('objetivo', '')}

Crie: Descrição detalhada do que inclui. Máximo 500 palavras.
"""
        upsell1 = agent.execute(upsell1_prompt, mode="AUTO")
        
        upsell2_prompt = f"""
PRODUTO: {product_name} ({self.niche})
UPSELL 2: {ofertas.get('upsell_2', {}).get('nome', 'Upsell Premium')}
Objetivo: {ofertas.get('upsell_2', {}).get('objetivo', '')}

Crie: Descrição detalhada. Máximo 500 palavras.
"""
        upsell2 = agent.execute(upsell2_prompt, mode="AUTO")
        
        self._log(f"⏱️ Tempo total: {time.time() - start_total:.1f}s")
        
        # Salva conteúdo
        self.outputs["CONTENT_FULL"] = core
        
        # Validação final
        if len(core) < 1000:
            self._log(f"❌ ERRO: CORE muito curto ({len(core)} chars)")
            raise ValueError(f"CONTENT_CORE inválido: apenas {len(core)} chars")
        
        self._save_asset("CONTENT_CORE", core)
        self._save_file("conteudo_core.md", core)
        
        if len(bump) > 100:
            self._save_asset("CONTENT_BUMP", bump)
            self._save_file("bump_conteudo.md", bump)
        
        if len(upsell1) > 100:
            self._save_asset("CONTENT_UPSELL_1", upsell1)
            self._save_file("upsell_1_conteudo.md", upsell1)
        
        if len(upsell2) > 100:
            self._save_asset("CONTENT_UPSELL_2", upsell2)
            self._save_file("upsell_2_conteudo.md", upsell2)
        
        print(f"\n{core[:800]}...\n")
    
    def step_4_copy(self):
        """Etapa 4: Copy de vendas para todas as ofertas."""
        self._log("=" * 70)
        self._log("✍️ ETAPA 4/6: COPY_ORANGE")
        self._log("=" * 70)
        
        agent = AgentManager.get_agent("COPY_ORANGE")
        input_text = f"""
Crie a copy de vendas para TODAS as ofertas.
Seções: PAGINA_VENDAS_CORE, BUMP_COPY, UPSELL_1_PAGINA, UPSELL_2_PAGINA, ANUNCIOS.

[ESTRATÉGIA]:
{self.outputs["ARCHITECT"][:2000]}

[CONTEÚDO]:
{self.outputs["CONTENT_FULL"][:4000]}

[REGRAS OBRIGATÓRIAS - QUALITY GATES]:
Para ser aprovado, a seção "PAGINA_VENDAS_CORE" deve ser LONGA (Long Form Copy) e conter explicitamente:
1. URGÊNCIA: Use palavras como "hoje", "agora", "oferta limitada".
2. ESCASSEZ: Mencione "vagas limitadas", "restam poucos", "última chance".
3. PROVA SOCIAL: Crie depoimentos fictícios ou cite "alunos satisfeitos".
4. GARANTIA: Ofereça "7 dias de garantia", "risco zero", "devolução".
5. CTA CLARO: "Clique aqui", "Compre agora", "Garanta sua vaga".

Gatilhos obrigatórios para aprovação automática.
"""
        
        start = time.time()
        output = agent.execute(input_text, mode="AUTO")
        self._log(f"⏱️ Tempo: {time.time() - start:.1f}s")
        
        self.outputs["COPY_FULL"] = output
        
        # Extrai e salva cada seção
        core_copy = self._extract_section(output, "PAGINA_VENDAS_CORE") or output
        bump_copy = self._extract_section(output, "BUMP_COPY")
        upsell1_copy = self._extract_section(output, "UPSELL_1_PAGINA")
        upsell2_copy = self._extract_section(output, "UPSELL_2_PAGINA")
        ads_copy = self._extract_section(output, "ANUNCIOS")
        
        self._save_asset("COPY_CORE", core_copy)
        self._save_file("copy_core.md", core_copy)
        
        if bump_copy:
            self._save_asset("COPY_BUMP", bump_copy)
            self._save_file("copy_bump.md", bump_copy)
        
        if upsell1_copy:
            self._save_asset("COPY_UPSELL_1", upsell1_copy)
            self._save_file("copy_upsell_1.md", upsell1_copy)
        
        if upsell2_copy:
            self._save_asset("COPY_UPSELL_2", upsell2_copy)
            self._save_file("copy_upsell_2.md", upsell2_copy)
        
        if ads_copy:
            self._save_asset("COPY_ADS", ads_copy)
            self._save_file("anuncios.md", ads_copy)
        
        self.outputs["COPY_CORE"] = core_copy
        self.outputs["COPY_UPSELL_1"] = upsell1_copy
        self.outputs["COPY_UPSELL_2"] = upsell2_copy
        
        print(f"\n{output[:800]}...\n")
    
    def step_5_art(self):
        """Etapa 5: Brand Kit."""
        self._log("=" * 70)
        self._log("🎨 ETAPA 5/6: ART_ORANGE")
        self._log("=" * 70)
        
        agent = AgentManager.get_agent("ART_ORANGE")
        input_text = f"""
Crie o Brand Kit visual para todas as páginas.

[ESTRATÉGIA]:
{self.outputs["ARCHITECT"][:1500]}

[COPY CORE]:
{self.outputs.get("COPY_CORE", "")[:1500]}
"""
        
        start = time.time()
        output = agent.execute(input_text, mode="AUTO")
        self._log(f"⏱️ Tempo: {time.time() - start:.1f}s")
        
        self.outputs["BRAND_KIT"] = output
        self._save_asset("BRAND_KIT_JSON", output)
        self._save_file("brand_kit.json", output)
        
        print(f"\n{output[:800]}...\n")
    
    def step_6_designer(self):
        """Etapa 6: HTML/CSS para todas as páginas."""
        self._log("=" * 70)
        self._log("💻 ETAPA 6/6: DESIGNER_ORANGE")
        self._log("=" * 70)
        
        agent = AgentManager.get_agent("DESIGNER_ORANGE")
        
        # Copia CSS Premium para diretório de output
        css_src = os.path.join(os.path.dirname(__file__), "templates", "premium.css")
        css_dest = os.path.join(self.output_dir, "premium.css")
        with open(css_src, 'r', encoding='utf-8') as f:
            css_content = f.read()
        with open(css_dest, 'w', encoding='utf-8') as f:
            f.write(css_content)
        self._log("🎨 Premium CSS copiado para output")

        # 6.1 Landing Core
        self._log("Gerando: landing_core.html")
        input_core = f"""
Gere o HTML completo da PÁGINA DE VENDAS PRINCIPAL.

ESTRUTURA OBRIGATÓRIA:
- Use `<link rel="stylesheet" href="premium.css">` no head.
- Use classes do CSS Premium: .container, .hero, .cta-button, .module-card.
- Typography: Use fontes 'Outfit' (títulos) e 'Poppins' (corpo).

[COPY]:
{self.outputs.get("COPY_CORE", "")}

[BRAND KIT]:
{self.outputs["BRAND_KIT"]}
"""
        html_core = agent.execute(input_core, mode="AUTO")
        html_core_clean = re.sub(r'```html\s*', '', html_core)
        html_core_clean = re.sub(r'```\s*', '', html_core_clean)
        html_core_clean = clean_html_markdown(html_core_clean)  # Remove **texto** residual
        
        self._save_asset("HTML_CORE", html_core_clean)
        self._save_file("landing_core.html", html_core_clean)
        
        # 6.2 Upsell 1 (se houver copy)
        if self.outputs.get("COPY_UPSELL_1"):
            self._log("Gerando: upsell_1.html")
            input_upsell1 = f"""
Gere o HTML completo da PÁGINA DE UPSELL 1.

[COPY]:
{self.outputs["COPY_UPSELL_1"]}

[BRAND KIT]:
{self.outputs["BRAND_KIT"]}
"""
            html_upsell1 = agent.execute(input_upsell1, mode="AUTO")
            html_upsell1_clean = re.sub(r'```html\s*', '', html_upsell1)
            html_upsell1_clean = re.sub(r'```\s*', '', html_upsell1_clean)
            html_upsell1_clean = clean_html_markdown(html_upsell1_clean)  # Remove **texto** residual
            
            self._save_asset("HTML_UPSELL_1", html_upsell1_clean)
            self._save_file("upsell_1.html", html_upsell1_clean)
        
        # 6.3 Upsell 2 (se houver copy)
        if self.outputs.get("COPY_UPSELL_2"):
            self._log("Gerando: upsell_2.html")
            input_upsell2 = f"""
Gere o HTML completo da PÁGINA DE UPSELL 2.

[COPY]:
{self.outputs["COPY_UPSELL_2"]}

[BRAND KIT]:
{self.outputs["BRAND_KIT"]}
"""
            html_upsell2 = agent.execute(input_upsell2, mode="AUTO")
            html_upsell2_clean = re.sub(r'```html\s*', '', html_upsell2)
            html_upsell2_clean = re.sub(r'```\s*', '', html_upsell2_clean)
            html_upsell2_clean = clean_html_markdown(html_upsell2_clean)  # Remove **texto** residual
            
            self._save_asset("HTML_UPSELL_2", html_upsell2_clean)
            self._save_file("upsell_2.html", html_upsell2_clean)
    
    def validate_definition_of_done(self) -> bool:
        """Valida se o projeto atende ao Definition of Done (verifica arquivos reais)."""
        self._log("=" * 70)
        self._log("✅ VALIDAÇÃO: Definition of Done")
        self._log("=" * 70)
        
        checks = []
        
        # 1. Estratégia (arquivo)
        estrategia_path = os.path.join(self.output_dir, "estrategia.json")
        if os.path.exists(estrategia_path):
            size = os.path.getsize(estrategia_path)
            checks.append((f"ARCHITECT_JSON existe ({size} bytes)", size > 500))
        else:
            checks.append(("ARCHITECT_JSON existe", False))
        
        # 2. Conteúdo Core (arquivo) - VALIDAÇÃO CRÍTICA
        core_path = os.path.join(self.output_dir, "conteudo_core.md")
        if os.path.exists(core_path):
            size = os.path.getsize(core_path)
            passed = size > 2000
            checks.append((f"CONTENT_CORE existe ({size} bytes, min 2000)", passed))
            if not passed:
                self._log(f"⚠️ ALERTA: conteudo_core.md tem apenas {size} bytes!")
        else:
            checks.append(("CONTENT_CORE existe", False))
        
        # 3. Copy Core (arquivo)
        copy_path = os.path.join(self.output_dir, "copy_core.md")
        if os.path.exists(copy_path):
            size = os.path.getsize(copy_path)
            checks.append((f"COPY_CORE existe ({size} bytes)", size > 300))
        else:
            checks.append(("COPY_CORE existe", False))
        
        # 4. Brand Kit (arquivo)
        brand_path = os.path.join(self.output_dir, "brand_kit.json")
        if os.path.exists(brand_path):
            size = os.path.getsize(brand_path)
            checks.append((f"BRAND_KIT_JSON existe ({size} bytes)", size > 100))
        else:
            checks.append(("BRAND_KIT_JSON existe", False))
        
        # 5. HTML Core (arquivo)
        html_path = os.path.join(self.output_dir, "landing_core.html")
        if os.path.exists(html_path):
            size = os.path.getsize(html_path)
            checks.append((f"HTML_CORE existe ({size} bytes)", size > 1000))
        else:
            checks.append(("HTML_CORE existe", False))
        
        # 6. Quality Gates System (Substitui validações individuais)
        self._log("-" * 30)
        self._log("🏆 Executando Quality Gates System...")
        
        # Coleta dados para avaliação
        project_data = {
            "niche": self.niche,
            "content": "",
            "copy": "",
            "html": ""
        }
        
        # Lê conteúdos se existirem
        if os.path.exists(core_path):
            with open(core_path, 'r', encoding='utf-8') as f: project_data["content"] = f.read()
            
        if os.path.exists(copy_path):
            with open(copy_path, 'r', encoding='utf-8') as f: project_data["copy"] = f.read()
            
        if os.path.exists(html_path):
            with open(html_path, 'r', encoding='utf-8') as f: project_data["html"] = f.read()

        # Avalia
        gates_system = QualityGates()
        result = gates_system.evaluate(project_data)
        
        # Loga relatório formatado
        report = gates_system.format_report(result)
        print(report)  # Print para debug visual imediato
        
        # Adiciona aos checks do pipeline
        checks.append((f"Quality Gates Decision: {result['decision']}", result['decision'] == "APPROVE"))
        
        # Loga detalhes dos gates falhados
        for gate in result["gates"]:
            icon = "✅" if gate["passed"] else "❌"
            if not gate["passed"]:
                self._log(f"   {icon} {gate['name']} FALHOU: {gate['message']}")
                if gate["critical"]:
                    self._log("       (Falha crítica impeditiva)")

        # Alinhamento Copy-Produto agora é parte dos Quality Gates (Gate 4)
        # Mantendo para compatibilidade visual nos logs se necessário, mas o gate mandatório é o acima.
        
        all_passed = all(c[1] for c in checks)
        
        for name, passed in checks:
            status = "✅" if passed else "❌"
            self._log(f"{status} {name}")
        
        return all_passed
    
    def package_product(self):
        """Empacota produto final em ZIP."""
        self._log("=" * 70)
        self._log("📦 EMPACOTAMENTO FINAL")
        self._log("=" * 70)
        
        zip_path = os.path.join(self.output_dir, "produto_final.zip")
        
        with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
            for filename in os.listdir(self.output_dir):
                if filename != "produto_final.zip":
                    filepath = os.path.join(self.output_dir, filename)
                    zipf.write(filepath, filename)
        
        self._log(f"📦 ZIP criado: {zip_path}")
        return zip_path
    
    def finalize(self, passed_dod: bool):
        """Finaliza projeto com status."""
        status = "DONE" if passed_dod else "INCOMPLETE"
        run_query(
            "UPDATE projects SET status = ? WHERE id = ?",
            (status, self.project_id),
            commit=True
        )
        self._log(f"🏁 Projeto finalizado com status: {status}")
    
    def run(self):
        """Executa o pipeline completo."""
        try:
            self.setup()
            self.step_1_research()
            self.step_2_architect()
            self.step_3_content()
            self.step_4_copy()
            self.step_5_art()
            self.step_6_designer()
            
            passed = self.validate_definition_of_done()
            
            if passed:
                self.package_product()
            
            self.finalize(passed)
            
            self._log("=" * 70)
            self._log("🎉 PIPELINE V2 COMPLETO!")
            self._log(f"📂 Output: {self.output_dir}")
            self._log("=" * 70)
            
            return passed
            
        except Exception as e:
            self._log(f"❌ ERRO NO PIPELINE: {str(e)}")
            raise


def main():
    """Executa o pipeline para Brigadeiros Gourmet."""
    pipeline = PipelineV2(
        niche="Brigadeiros Gourmet para Renda Extra",
        project_title="Guia Brigadeiro Lucrativo V2"
    )
    pipeline.run()


if __name__ == "__main__":
    main()
