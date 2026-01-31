"""
Pós-processador para limpar outputs do pipeline.
Remove markdown residual do HTML e valida conteúdo.
"""
import re
import os


def clean_html_markdown(html_content: str) -> str:
    """Remove markdown residual do HTML gerado pelos agentes."""
    # Remove **texto** → <strong>texto</strong>
    html = re.sub(r'\*\*([^*]+)\*\*', r'<strong>\1</strong>', html_content)
    # Remove *texto* → <em>texto</em>
    html = re.sub(r'(?<!\*)\*([^*]+)\*(?!\*)', r'<em>\1</em>', html)
    # Remove ``` code blocks residuais
    html = re.sub(r'```[\w]*\n?', '', html)
    return html


def validate_content_context(content: str, product_keywords: list) -> bool:
    """
    Valida se o conteúdo está no contexto do produto.
    Retorna True se pelo menos 30% das keywords aparecem no conteúdo.
    """
    content_lower = content.lower()
    matches = sum(1 for kw in product_keywords if kw.lower() in content_lower)
    return matches >= len(product_keywords) * 0.3


def detect_contamination(content: str, forbidden_keywords: list) -> list:
    """
    Detecta palavras proibidas no conteúdo.
    Retorna lista de palavras encontradas.
    """
    content_lower = content.lower()
    found = [kw for kw in forbidden_keywords if kw.lower() in content_lower]
    return found


def process_all_html_files(output_dir: str) -> dict:
    """
    Processa todos os arquivos HTML de um diretório de output.
    Retorna dict com arquivos processados e erros.
    """
    results = {"processed": [], "errors": []}
    
    for filename in os.listdir(output_dir):
        if filename.endswith('.html'):
            filepath = os.path.join(output_dir, filename)
            try:
                with open(filepath, 'r', encoding='utf-8') as f:
                    content = f.read()
                
                cleaned = clean_html_markdown(content)
                
                with open(filepath, 'w', encoding='utf-8') as f:
                    f.write(cleaned)
                
                results["processed"].append(filename)
            except Exception as e:
                results["errors"].append({"file": filename, "error": str(e)})
    
    return results


# Keywords para validação de brigadeiros
BRIGADEIRO_KEYWORDS = [
    "brigadeiro", "chocolate", "leite condensado", "docinho", "doce",
    "gourmet", "confeitaria", "forminha", "granulado", "enrolar"
]

# Palavras proibidas para produtos de brigadeiros
BRIGADEIRO_FORBIDDEN = [
    "sabonete", "cosmético", "risoto", "costelinha", "baião",
    "carne", "peixe", "salmão", "carpaccio", "restaurante"
]
