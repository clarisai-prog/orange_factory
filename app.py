import streamlit as st
from src.database import run_query
from src.agents import AgentManager
import pandas as pd
import os
from dotenv import load_dotenv

load_dotenv()

# Configuração da Página
st.set_page_config(page_title="Fábrica Laranja SaaS", page_icon="🍊", layout="wide")

# Inicialização da Sessão
if 'user' not in st.session_state:
    st.session_state.user = None
if 'active_project_id' not in st.session_state:
    st.session_state.active_project_id = None

# --- TELA DE LOGIN ---
def login_screen():
    st.title("🍊 Fábrica Laranja SaaS")
    st.subheader("Entrar no Sistema")
    
    email = st.text_input("E-mail", "admin@orange.factory")
    password = st.text_input("Senha", type="password", value="admin123")
    
    if st.button("Entrar"):
        users = run_query("SELECT * FROM users WHERE email = ?", (email,))
        if users:
            st.session_state.user = dict(users[0])
            st.rerun()
        else:
            st.error("Usuário não encontrado.")

# --- DASHBOARD (Painel de Controle) ---
def dashboard_screen():
    st.title(f"Bem-vindo, {st.session_state.user['email']}")
    
    with st.expander("➕ Criar Novo Projeto"):
        new_title = st.text_input("Nome do Projeto")
        new_niche = st.text_input("Nicho de Mercado")
        if st.button("Iniciar Projeto"):
            if not new_title:
                st.warning("Por favor, dê um nome ao projeto.")
            else:
                proj_id = run_query(
                    "INSERT INTO projects (user_id, title, niche, status) VALUES (?, ?, ?, ?)", 
                    (st.session_state.user['id'], new_title, new_niche, 'IDEA'),
                    commit=True
                )
                st.session_state.active_project_id = proj_id
                st.success(f"Projeto '{new_title}' criado com sucesso! 🚀")
                st.rerun()

    st.subheader("Seus Projetos")
    projects = run_query("SELECT * FROM projects WHERE user_id = ?", (st.session_state.user['id'],))
    
    if projects:
        for p in projects:
            col1, col2 = st.columns([3, 1])
            with col1:
                st.markdown(f"**{p['title']}** - *{p['niche']}*")
            with col2:
                if st.button(f"Abrir", key=f"open_{p['id']}"):
                    st.session_state.active_project_id = p['id']
                    st.rerun()
            st.divider()
    else:
        st.info("Nenhum projeto encontrado. Bora criar o primeiro?")

# --- THE COCKPIT (Editor do Projeto) ---
def cockpit_screen():
    project = run_query("SELECT * FROM projects WHERE id = ?", (st.session_state.active_project_id,))[0]
    
    st.sidebar.title(f"🍊 {project['title']}")
    if st.sidebar.button("⬅ Voltar ao Painel"):
        st.session_state.active_project_id = None
        st.rerun()

    # Configuração da API
    env_key = os.environ.get("PERPLEXITY_API_KEY", "")
    st.sidebar.markdown(f"**API**: {'🟢 Ativa' if env_key else '🔴 Inativa'}")
    
    new_key = st.sidebar.text_input("Trocar API Key", type="password")
    if new_key:
        os.environ["PERPLEXITY_API_KEY"] = new_key
        st.sidebar.success("Chave atualizada!")
        
    # Navegação do Pipeline (NOVAS CHAVES _ORANGE)
    step_map = {
        "RESEARCH_ORANGE": "0. Pesquisa de Mercado",
        "ARCHITECT_ORANGE": "1. Estratégia (Syllabus)", 
        "CONTENT_ORANGE": "2. Conteúdo (Aulas)", 
        "COPY_ORANGE": "3. Copywriting (Vendas)", 
        "ART_ORANGE": "4. Direção de Arte",
        "DESIGNER_ORANGE": "5. Frontend (Página)"
    }
    
    reverse_step_map = {v: k for k, v in step_map.items()}
    
    selected_step_label = st.sidebar.radio("Etapas da Criação", list(step_map.values()))
    current_step = reverse_step_map[selected_step_label]
    
    st.header(f"Fase: {selected_step_label}")
    st.info(f"Nicho: **{project['niche']}**")
    
    mode = st.radio("Modo de Operação", ["🤖 AUTO (IA)", "✍️ MANUAL"], horizontal=True)
    agent = AgentManager.get_agent(current_step)
    
    # INJEÇÃO DE CONTEXTO INTELIGENTE
    user_input = ""
    default_instruction = ""
    
    if "AUTO" in mode:
        if current_step == "RESEARCH_ORANGE":
            default_instruction = f"Pesquise profundamente sobre o nicho: {project['niche']}. Foque em concorrentes, preços e dores do público brasileiro."
        
        elif current_step == "ARCHITECT_ORANGE":
            # Busca a pesquisa anterior
            res_data = run_query("SELECT content FROM project_assets WHERE project_id=? AND asset_type='RESEARCH_ORANGE' ORDER BY id DESC LIMIT 1", (project['id'],))
            
            base_prompt = f"Crie a estratégia para o nicho de {project['niche']}."
            if res_data:
                research_content = res_data[0]['content']
                base_prompt += f"\n\n[DADOS DE PESQUISA REAL]:\n{research_content}"
                st.success("✨ Dados do RESEARCH_ORANGE injetados!")
            else:
                st.warning("⚠️ Nenhuma pesquisa encontrada. Rode o Passo 0 primeiro.")
            
            default_instruction = base_prompt
        
        elif current_step == "CONTENT_ORANGE":
            # Busca a estratégia anterior
            strat_data = run_query("SELECT content FROM project_assets WHERE project_id=? AND asset_type='ARCHITECT_ORANGE' ORDER BY id DESC LIMIT 1", (project['id'],))
            base_prompt = f"Crie o conteúdo para o produto."
            if strat_data:
                base_prompt += f"\n\n[ESTRATÉGIA APROVADA]:\n{strat_data[0]['content']}"
                st.success("✨ Dados do ARCHITECT_ORANGE injetados!")
            default_instruction = base_prompt

        elif current_step == "COPY_ORANGE":
            # Busca conteúdo + estratégia
            strat_data = run_query("SELECT content FROM project_assets WHERE project_id=? AND asset_type='ARCHITECT_ORANGE' ORDER BY id DESC LIMIT 1", (project['id'],))
            content_data = run_query("SELECT content FROM project_assets WHERE project_id=? AND asset_type='CONTENT_ORANGE' ORDER BY id DESC LIMIT 1", (project['id'],))
            base_prompt = f"Crie a copy de vendas."
            if strat_data:
                base_prompt += f"\n\n[ESTRATÉGIA]:\n{strat_data[0]['content']}"
            if content_data:
                base_prompt += f"\n\n[CONTEÚDO]:\n{content_data[0]['content']}"
            if strat_data or content_data:
                st.success("✨ Contexto injetado!")
            default_instruction = base_prompt

        elif current_step == "ART_ORANGE":
            copy_data = run_query("SELECT content FROM project_assets WHERE project_id=? AND asset_type='COPY_ORANGE' ORDER BY id DESC LIMIT 1", (project['id'],))
            base_prompt = f"Crie o Brand Kit."
            if copy_data:
                base_prompt += f"\n\n[COPY]:\n{copy_data[0]['content'][:2000]}"
                st.success("✨ Copy injetada!")
            default_instruction = base_prompt

        elif current_step == "DESIGNER_ORANGE":
            copy_data = run_query("SELECT content FROM project_assets WHERE project_id=? AND asset_type='COPY_ORANGE' ORDER BY id DESC LIMIT 1", (project['id'],))
            art_data = run_query("SELECT content FROM project_assets WHERE project_id=? AND asset_type='ART_ORANGE' ORDER BY id DESC LIMIT 1", (project['id'],))
            base_prompt = f"Gere o HTML/CSS da página de vendas."
            if copy_data:
                base_prompt += f"\n\n[COPY FINAL]:\n{copy_data[0]['content']}"
            if art_data:
                base_prompt += f"\n\n[BRAND KIT]:\n{art_data[0]['content']}"
            if copy_data or art_data:
                st.success("✨ Copy + Brand Kit injetados!")
            default_instruction = base_prompt
            
        else:
            default_instruction = f"Gere o {current_step} para o projeto."

        user_input = st.text_area("Instruções para o Agente", value=default_instruction, height=250)
    else:
        user_input = st.text_area("Conteúdo Manual / Rascunho", height=250)

    if 'current_output' not in st.session_state:
        st.session_state.current_output = ""

    # Botão de Ação
    if st.button("⚡ EXECUTAR AGENTE" if "AUTO" in mode else "💾 PROCESSAR"):
        with st.spinner(f"Agente {agent.name} trabalhando..."):
            res = agent.execute(user_input, "AUTO" if "AUTO" in mode else "MANUAL")
            st.session_state.current_output = res
            
    # Editor Final
    st.subheader("Resultado / Editor Final")
    final_content = st.text_area("Edite antes de salvar", value=st.session_state.current_output, height=400)
    
    if st.button("✅ APROVAR E AVANÇAR"):
        if not final_content:
            st.warning("O conteúdo está vazio.")
        else:
            run_query(
                "INSERT INTO project_assets (project_id, user_id, asset_type, content) VALUES (?, ?, ?, ?)",
                (project['id'], st.session_state.user['id'], current_step, final_content),
                commit=True
            )
            run_query(
                "INSERT INTO logs (project_id, user_id, agent_name, action) VALUES (?, ?, ?, ?)",
                (project['id'], st.session_state.user['id'], agent.name, f"APPROVED_{current_step}"),
                commit=True
            )
            st.balloons()
            st.success("Salvo com sucesso! Avance para a próxima etapa.")

def main():
    if not st.session_state.user:
        login_screen()
    elif st.session_state.active_project_id:
        cockpit_screen()
    else:
        dashboard_screen()

if __name__ == "__main__":
    main()
