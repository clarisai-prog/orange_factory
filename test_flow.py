from src.database import run_query, init_db
from src.agents import AgentManager
import time

def test_pipeline():
    print("🍊 INICIANDO TESTE DO PIPELINE FABRICA LARANJA...\n")
    
    # 0. Setup (Garante DB limpo ou existente)
    # init_db() # Não vamos resetar para não perder dados, apenas usar o existente
    
    # 1. Login Simulado (Pegando User ID)
    users = run_query("SELECT * FROM users LIMIT 1")
    if not users:
        print("❌ Erro: Nenhum usuário encontrado. Rode o app.py primeiro.")
        return
    user_id = users[0]['id']
    print(f"✅ Usuário autenticado: ID {user_id}")

    # 2. Criar Projeto
    project_title = f"Projeto Teste {int(time.time())}"
    proj_id = run_query(
        "INSERT INTO projects (user_id, title, niche, status) VALUES (?, ?, ?, ?)", 
        (user_id, project_title, "Emagrecimento com Chocolate", 'TESTING'),
        commit=True
    )
    print(f"✅ Projeto Criado: '{project_title}' (ID {proj_id})")

    # Mapeamento do Pipeline
    steps = ["STRAT", "CONTENT", "COPY", "ART", "DESIGNER"]
    
    # 3. Executar Pipeline
    for step in steps:
        print(f"\n--- Testando Etapa: {step} ---")
        agent = AgentManager.get_agent(step)
        
        # Alternar Modos para teste
        mode = "AUTO" if step in ["STRAT", "COPY", "ART"] else "MANUAL"
        print(f"🔹 Modo: {mode}")
        
        # Execução
        input_data = f"Input de teste para {step}"
        if mode == "AUTO":
            output = agent.execute(input_data, mode="AUTO")
            print(f"   🤖 Output IA (Preview): {output[:50].strip()}...")
        else:
            output = f"Conteúdo manual escrito pelo humano para {step}."
            print(f"   ✍️ Input Manual: {output}")
        
        # Salvar no Banco (Commit)
        run_query(
            "INSERT INTO project_assets (project_id, user_id, asset_type, content) VALUES (?, ?, ?, ?)",
            (proj_id, user_id, step, output),
            commit=True
        )
        print(f"   💾 Salvo no DB com sucesso.")

    # 4. Verificação Final
    print("\n--- Verificação Final de Integridade ---")
    assets = run_query("SELECT asset_type, content FROM project_assets WHERE project_id = ?", (proj_id,))
    
    if len(assets) == 5:
        print("✅ SUCESSO! Todos os 5 assets foram gerados e salvos.")
        print("🎉 O fluxo AGENTE -> BANCO -> AGENTE está funcional.")
    else:
        print(f"❌ FALHA: Esperado 5 assets, encontrado {len(assets)}.")

if __name__ == "__main__":
    test_pipeline()
