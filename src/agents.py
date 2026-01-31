import yaml
import os
import time
import json
import re
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

CONFIG_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'config', 'prompts.yaml')

def load_prompts():
    if not os.path.exists(CONFIG_PATH):
        print(f"⚠️ Config not found at {CONFIG_PATH}")
        return {}
    with open(CONFIG_PATH, 'r', encoding='utf-8') as f:
        return yaml.safe_load(f)

PROMPTS = load_prompts()

class BaseAgent:
    def __init__(self, agent_id):
        self.agent_id = agent_id
        # Busca na seção 'personas' (nova estrutura do YAML)
        self.agent_config = PROMPTS.get('personas', {}).get(agent_id, {})
        
        self.name = self.agent_config.get('name', f'Agente {agent_id}')
        self.role = self.agent_config.get('role', 'Genérico')
        self.provider = self.agent_config.get('provider', 'perplexity')
        self.model = self.agent_config.get('model', 'sonar-pro')
        # Campo 'instructions' ao invés de 'system_prompt'
        self.system_prompt = self.agent_config.get('instructions', '')
        
        print(f"🤖 Agente: {self.name} | Provider: {self.provider} | Model: {self.model}")

    def execute(self, user_input, mode='AUTO'):
        if "MANUAL" in mode:
            return f"[ENTRADA MANUAL SALVA]\n\n{user_input}"
        
        api_key = os.environ.get("PERPLEXITY_API_KEY")
        if api_key:
            return self._real_generation(user_input, api_key)
        else:
            time.sleep(1.0)
            return self._mock_generation(user_input)

    def _real_generation(self, user_input, api_key):
        try:
            if self.provider == "gemini":
                # Usar SDK do Google para Gemini
                import google.generativeai as genai
                google_key = os.environ.get("GOOGLE_API_KEY")
                if not google_key:
                    return "❌ ERRO: GOOGLE_API_KEY não configurada no .env"
                genai.configure(api_key=google_key)
                model = genai.GenerativeModel(self.model)
                full_prompt = f"{self.system_prompt}\n\n---\n\n{user_input}"
                response = model.generate_content(full_prompt)
                return response.text
            else:
                # Default: Perplexity via OpenAI SDK
                client = OpenAI(api_key=api_key, base_url="https://api.perplexity.ai")
                messages = [
                    {"role": "system", "content": self.system_prompt},
                    {"role": "user", "content": user_input}
                ]
                response = client.chat.completions.create(
                    model=self.model,
                    messages=messages,
                    temperature=0.7, 
                )
                return response.choices[0].message.content
        except Exception as e:
            return f"❌ ERRO API ({self.provider}): {str(e)}"

    def _mock_generation(self, input_data):
        return f"""
---
[SIMULAÇÃO - {self.name}]
[Role]: {self.role}
[Provider Alvo]: {self.provider} | [Model]: {self.model}

Configure PERPLEXITY_API_KEY no .env ou Sidebar para usar o modelo real.

[Input recebido]: {input_data[:100]}...
---
"""

class AgentManager:
    @staticmethod
    def get_agent(step_name):
        # Chaves válidas agora são _ORANGE
        valid_agents = [
            "RESEARCH_ORANGE", 
            "ARCHITECT_ORANGE", 
            "CONTENT_ORANGE", 
            "COPY_ORANGE", 
            "ART_ORANGE", 
            "DESIGNER_ORANGE"
        ]
        
        if step_name in valid_agents:
            return BaseAgent(step_name)
        else:
            print(f"⚠️ Passo desconhecido '{step_name}'")
            return BaseAgent("RESEARCH_ORANGE")  # Fallback seguro
