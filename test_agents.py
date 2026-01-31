"""
Teste Comportamental dos Agentes - Orange Factory
Valida carregamento do YAML e execução básica de cada persona.
"""
from src.agents import AgentManager, PROMPTS
from src.database import run_query, init_db
import os
import time

def test_yaml_loading():
    """Testa se o YAML foi carregado corretamente."""
    print("=" * 60)
    print("TESTE 1: Carregamento do YAML")
    print("=" * 60)
    
    if not PROMPTS:
        print("❌ FALHA: YAML não carregado ou vazio.")
        return False
    
    personas = PROMPTS.get('personas', {})
    if not personas:
        print("❌ FALHA: Seção 'personas' não encontrada no YAML.")
        return False
    
    print(f"✅ YAML carregado. Personas encontradas: {list(personas.keys())}")
    return True

def test_agent_instantiation():
    """Testa a instanciação de cada agente."""
    print("\n" + "=" * 60)
    print("TESTE 2: Instanciação dos Agentes")
    print("=" * 60)
    
    agents_to_test = [
        "RESEARCH_ORANGE",
        "ARCHITECT_ORANGE",
        "CONTENT_ORANGE",
        "COPY_ORANGE",
        "ART_ORANGE",
        "DESIGNER_ORANGE"
    ]
    
    all_passed = True
    
    for agent_id in agents_to_test:
        agent = AgentManager.get_agent(agent_id)
        
        # Verifica se o nome não é genérico
        is_valid = agent.name != f"Agente {agent_id}" and agent.system_prompt != ""
        
        status = "✅" if is_valid else "❌"
        print(f"{status} {agent_id}")
        print(f"   Nome: {agent.name}")
        print(f"   Provider: {agent.provider}")
        print(f"   Model: {agent.model}")
        print(f"   Prompt: {len(agent.system_prompt)} chars")
        
        if not is_valid:
            all_passed = False
        print()
    
    return all_passed

def test_agent_execution():
    """Testa a execução de RESEARCH e ARCHITECT (Mock ou Real)."""
    print("\n" + "=" * 60)
    print("TESTE 3: Execução dos Agentes (RESEARCH + ARCHITECT)")
    print("=" * 60)
    
    api_key = os.environ.get("PERPLEXITY_API_KEY")
    mode = "REAL (API)" if api_key else "MOCK (Simulação)"
    print(f"Modo de execução: {mode}\n")
    
    # Teste RESEARCH_ORANGE
    print("--- Testando RESEARCH_ORANGE ---")
    research_agent = AgentManager.get_agent("RESEARCH_ORANGE")
    research_input = "Pesquise o nicho de 'Brigadeiros Gourmet para Renda Extra' no Brasil."
    
    start = time.time()
    research_output = research_agent.execute(research_input, mode="AUTO")
    elapsed = time.time() - start
    
    print(f"⏱️ Tempo: {elapsed:.2f}s")
    print(f"📊 Output (primeiros 500 chars):\n{research_output[:500]}...\n")
    
    # Teste ARCHITECT_ORANGE (com injeção do output do Research)
    print("--- Testando ARCHITECT_ORANGE (com contexto do Research) ---")
    architect_agent = AgentManager.get_agent("ARCHITECT_ORANGE")
    architect_input = f"""
Crie a estratégia para um produto low ticket no nicho de Brigadeiros Gourmet.

[DADOS DE PESQUISA]:
{research_output}
"""
    
    start = time.time()
    architect_output = architect_agent.execute(architect_input, mode="AUTO")
    elapsed = time.time() - start
    
    print(f"⏱️ Tempo: {elapsed:.2f}s")
    print(f"📊 Output (primeiros 500 chars):\n{architect_output[:500]}...\n")
    
    # Verifica se não houve erro
    has_error = "❌ ERRO" in research_output or "❌ ERRO" in architect_output
    
    if has_error:
        print("❌ FALHA: Um ou mais agentes retornaram erro.")
        return False
    else:
        print("✅ SUCESSO: Ambos os agentes executaram sem erro.")
        return True

def run_all_tests():
    print("\n🍊 ORANGE FACTORY - SUITE DE TESTES COMPORTAMENTAIS 🍊\n")
    
    results = []
    
    results.append(("YAML Loading", test_yaml_loading()))
    results.append(("Agent Instantiation", test_agent_instantiation()))
    results.append(("Agent Execution", test_agent_execution()))
    
    print("\n" + "=" * 60)
    print("RESUMO DOS TESTES")
    print("=" * 60)
    
    for name, passed in results:
        status = "✅ PASS" if passed else "❌ FAIL"
        print(f"{status} - {name}")
    
    all_passed = all(r[1] for r in results)
    print("\n" + ("🎉 TODOS OS TESTES PASSARAM!" if all_passed else "⚠️ ALGUNS TESTES FALHARAM."))
    
    return all_passed

if __name__ == "__main__":
    run_all_tests()
