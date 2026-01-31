"""
Pipeline Completo - Orange Factory
Executa todas as 6 etapas para criar um produto digital do zero.
"""
from src.agents import AgentManager
from src.database import run_query
import time
import os
import json

# Configuração do Produto
NICHE = "Brigadeiros Gourmet para Renda Extra"
PROJECT_TITLE = "Guia Brigadeiro Lucrativo"

def create_project(user_id, title, niche):
    """Cria um novo projeto no banco."""
    proj_id = run_query(
        "INSERT INTO projects (user_id, title, niche, status) VALUES (?, ?, ?, ?)", 
        (user_id, title, niche, 'PIPELINE_TEST'),
        commit=True
    )
    return proj_id

def save_asset(project_id, user_id, asset_type, content):
    """Salva um asset no banco."""
    run_query(
        "INSERT INTO project_assets (project_id, user_id, asset_type, content) VALUES (?, ?, ?, ?)",
        (project_id, user_id, asset_type, content),
        commit=True
    )

def run_full_pipeline():
    print("=" * 70)
    print("🍊 ORANGE FACTORY - PIPELINE COMPLETO")
    print(f"📦 Produto: {PROJECT_TITLE}")
    print(f"🎯 Nicho: {NICHE}")
    print("=" * 70)
    
    # Verifica API Key
    api_key = os.environ.get("PERPLEXITY_API_KEY")
    if not api_key:
        print("❌ ERRO: PERPLEXITY_API_KEY não encontrada. Configure no .env ou ambiente.")
        return
    
    print("✅ API Key detectada. Iniciando pipeline...\n")
    
    # Pega user_id do admin
    users = run_query("SELECT id FROM users LIMIT 1")
    user_id = users[0]['id']
    
    # Cria projeto
    project_id = create_project(user_id, PROJECT_TITLE, NICHE)
    print(f"📁 Projeto criado: ID {project_id}\n")
    
    # Armazena outputs para encadeamento
    outputs = {}
    
    # ========== ETAPA 1: RESEARCH ==========
    print("=" * 70)
    print("🔍 ETAPA 1/6: RESEARCH_ORANGE (Pesquisa de Mercado)")
    print("=" * 70)
    
    research_agent = AgentManager.get_agent("RESEARCH_ORANGE")
    research_input = f"""
Pesquise profundamente sobre o nicho: {NICHE}
Foque em:
- Concorrentes brasileiros que vendem cursos, ebooks ou mentorias sobre brigadeiro/confeitaria caseira
- Faixa de preços praticados (produtos de entrada, médios e premium)
- Dores e reclamações reais de quem quer começar a vender brigadeiro
- Oportunidades de diferenciação
"""
    
    start = time.time()
    research_output = research_agent.execute(research_input, mode="AUTO")
    elapsed = time.time() - start
    
    outputs["RESEARCH"] = research_output
    save_asset(project_id, user_id, "RESEARCH_ORANGE", research_output)
    
    print(f"⏱️ Tempo: {elapsed:.1f}s")
    print(f"📄 Output salvo ({len(research_output)} chars)")
    print("-" * 70)
    print(research_output[:800])
    print("...\n")
    
    # ========== ETAPA 2: ARCHITECT ==========
    print("=" * 70)
    print("📐 ETAPA 2/6: ARCHITECT_ORANGE (Estratégia)")
    print("=" * 70)
    
    architect_agent = AgentManager.get_agent("ARCHITECT_ORANGE")
    architect_input = f"""
Crie a estratégia completa para um produto low ticket no nicho de {NICHE}.

[DADOS DE PESQUISA DE MERCADO]:
{outputs["RESEARCH"]}
"""
    
    start = time.time()
    architect_output = architect_agent.execute(architect_input, mode="AUTO")
    elapsed = time.time() - start
    
    outputs["ARCHITECT"] = architect_output
    save_asset(project_id, user_id, "ARCHITECT_ORANGE", architect_output)
    
    print(f"⏱️ Tempo: {elapsed:.1f}s")
    print(f"📄 Output salvo ({len(architect_output)} chars)")
    print("-" * 70)
    print(architect_output[:800])
    print("...\n")
    
    # ========== ETAPA 3: CONTENT ==========
    print("=" * 70)
    print("📚 ETAPA 3/6: CONTENT_ORANGE (Conteúdo)")
    print("=" * 70)
    
    content_agent = AgentManager.get_agent("CONTENT_ORANGE")
    content_input = f"""
Crie o conteúdo completo do produto baseado na estratégia abaixo.

[ESTRATÉGIA APROVADA]:
{outputs["ARCHITECT"]}
"""
    
    start = time.time()
    content_output = content_agent.execute(content_input, mode="AUTO")
    elapsed = time.time() - start
    
    outputs["CONTENT"] = content_output
    save_asset(project_id, user_id, "CONTENT_ORANGE", content_output)
    
    print(f"⏱️ Tempo: {elapsed:.1f}s")
    print(f"📄 Output salvo ({len(content_output)} chars)")
    print("-" * 70)
    print(content_output[:800])
    print("...\n")
    
    # ========== ETAPA 4: COPY ==========
    print("=" * 70)
    print("✍️ ETAPA 4/6: COPY_ORANGE (Copywriting)")
    print("=" * 70)
    
    copy_agent = AgentManager.get_agent("COPY_ORANGE")
    copy_input = f"""
Crie a copy de vendas completa.

[ESTRATÉGIA]:
{outputs["ARCHITECT"][:2000]}

[CONTEÚDO DO PRODUTO]:
{outputs["CONTENT"][:3000]}
"""
    
    start = time.time()
    copy_output = copy_agent.execute(copy_input, mode="AUTO")
    elapsed = time.time() - start
    
    outputs["COPY"] = copy_output
    save_asset(project_id, user_id, "COPY_ORANGE", copy_output)
    
    print(f"⏱️ Tempo: {elapsed:.1f}s")
    print(f"📄 Output salvo ({len(copy_output)} chars)")
    print("-" * 70)
    print(copy_output[:800])
    print("...\n")
    
    # ========== ETAPA 5: ART ==========
    print("=" * 70)
    print("🎨 ETAPA 5/6: ART_ORANGE (Brand Kit)")
    print("=" * 70)
    
    art_agent = AgentManager.get_agent("ART_ORANGE")
    art_input = f"""
Crie o Brand Kit para a página de vendas.

[COPY]:
{outputs["COPY"][:1500]}
"""
    
    start = time.time()
    art_output = art_agent.execute(art_input, mode="AUTO")
    elapsed = time.time() - start
    
    outputs["ART"] = art_output
    save_asset(project_id, user_id, "ART_ORANGE", art_output)
    
    print(f"⏱️ Tempo: {elapsed:.1f}s")
    print(f"📄 Output salvo ({len(art_output)} chars)")
    print("-" * 70)
    print(art_output[:800])
    print("...\n")
    
    # ========== ETAPA 6: DESIGNER ==========
    print("=" * 70)
    print("💻 ETAPA 6/6: DESIGNER_ORANGE (HTML/CSS)")
    print("=" * 70)
    
    designer_agent = AgentManager.get_agent("DESIGNER_ORANGE")
    designer_input = f"""
Gere o código HTML/CSS completo da página de vendas.

[COPY FINAL]:
{outputs["COPY"]}

[BRAND KIT]:
{outputs["ART"]}
"""
    
    start = time.time()
    designer_output = designer_agent.execute(designer_input, mode="AUTO")
    elapsed = time.time() - start
    
    outputs["DESIGNER"] = designer_output
    save_asset(project_id, user_id, "DESIGNER_ORANGE", designer_output)
    
    print(f"⏱️ Tempo: {elapsed:.1f}s")
    print(f"📄 Output salvo ({len(designer_output)} chars)")
    print("-" * 70)
    print(designer_output[:800])
    print("...\n")
    
    # ========== RESUMO FINAL ==========
    print("=" * 70)
    print("🎉 PIPELINE COMPLETO!")
    print("=" * 70)
    print(f"📁 Projeto ID: {project_id}")
    print(f"📦 Produto: {PROJECT_TITLE}")
    print(f"🎯 Nicho: {NICHE}")
    print("\n📊 Assets Gerados:")
    for key, value in outputs.items():
        print(f"   - {key}: {len(value)} chars")
    
    # Salva HTML em arquivo para visualização
    html_path = os.path.join(os.path.dirname(__file__), 'output', 'landing_page.html')
    os.makedirs(os.path.dirname(html_path), exist_ok=True)
    with open(html_path, 'w', encoding='utf-8') as f:
        f.write(outputs["DESIGNER"])
    print(f"\n🌐 Página de Vendas salva em: {html_path}")
    print("\nAbra o arquivo no navegador para visualizar!")

if __name__ == "__main__":
    run_full_pipeline()
