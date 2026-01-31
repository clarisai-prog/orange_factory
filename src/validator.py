"""
Validadores de alinhamento para Orange Factory Pipeline.
Garante que copy não promete algo que produto não entrega.
"""


def validate_copy_product_alignment(copy: str, content: str) -> dict:
    """
    Verifica se copy não promete algo que produto não tem.
    
    Args:
        copy: Texto da copy de vendas
        content: Conteúdo do produto (todos os módulos)
    
    Returns:
        dict com 'aligned' (bool) e 'issues' (lista de problemas)
    """
    issues = []
    
    # Keywords de promessa → keywords de entrega
    promises = {
        "receitas": {
            "copy_keywords": ["receita", "receitas", "como fazer", "passo a passo culinário"],
            "content_keywords": ["ingredientes", "modo de preparo", "rendimento", "receita de"],
            "min_occurrences": 5  # Pelo menos 5 receitas mencionadas
        },
        "planilha": {
            "copy_keywords": ["planilha", "excel", "spreadsheet", "calculadora"],
            "content_keywords": ["planilha", "tabela", "cálculo", "fórmula"],
            "min_occurrences": 1
        },
        "templates": {
            "copy_keywords": ["template", "modelo", "molde", "pronto para usar"],
            "content_keywords": ["template", "modelo", "copie e cole", "editável"],
            "min_occurrences": 1
        },
        "embalagens": {
            "copy_keywords": ["embalagem", "embalagens", "apresentação"],
            "content_keywords": ["forminha", "caixinha", "etiqueta", "embalagem"],
            "min_occurrences": 3
        }
    }
    
    copy_lower = copy.lower()
    content_lower = content.lower()
    
    for feature, config in promises.items():
        # Copy promete esta feature?
        copy_promises = any(kw in copy_lower for kw in config["copy_keywords"])
        
        if not copy_promises:
            continue
        
        # Produto entrega?
        occurrences = sum(content_lower.count(kw) for kw in config["content_keywords"])
        product_delivers = occurrences >= config["min_occurrences"]
        
        if copy_promises and not product_delivers:
            issues.append({
                "feature": feature,
                "severity": "CRITICAL",
                "message": f"Copy promete '{feature}' mas produto tem apenas {occurrences} menções (mínimo: {config['min_occurrences']})",
                "copy_keywords_found": [kw for kw in config["copy_keywords"] if kw in copy_lower],
                "content_occurrences": occurrences
            })
    
    return {
        "aligned": len(issues) == 0,
        "issues": issues,
        "total_issues": len(issues)
    }


def validate_syllabus_has_recipes(syllabus: list, niche: str) -> dict:
    """
    Valida se syllabus tem módulo de receitas para nichos alimentícios.
    
    Args:
        syllabus: Lista de módulos do syllabus
        niche: Nicho do produto
    
    Returns:
        dict com 'has_recipes' (bool) e 'recommendation'
    """
    food_keywords = [
        "brigadeiro", "bolo", "doce", "salgado", "culinária", "receita",
        "comida", "gastronomia", "confeitaria", "cozinha", "alimento"
    ]
    
    niche_lower = niche.lower()
    is_food_niche = any(kw in niche_lower for kw in food_keywords)
    
    if not is_food_niche:
        return {"has_recipes": True, "is_food_niche": False, "recommendation": None}
    
    # Verifica se syllabus tem módulo de receitas
    module_titles = [m.get("titulo", "").lower() for m in syllabus]
    has_recipe_module = any("receita" in t or "como fazer" in t for t in module_titles)
    
    recommendation = None
    if not has_recipe_module:
        recommendation = {
            "action": "inject_module",
            "module": {
                "modulo": len(syllabus) + 1,
                "titulo": "Receitas Exclusivas e Práticas",
                "objetivo": "Ensinar 15-20 receitas completas do tema com ingredientes, modo de preparo e rendimento"
            }
        }
    
    return {
        "has_recipes": has_recipe_module,
        "is_food_niche": True,
        "recommendation": recommendation
    }


def get_alignment_score(copy: str, content: str) -> float:
    """
    Calcula score de alinhamento entre copy e produto.
    
    Returns:
        Score de 0.0 a 10.0
    """
    result = validate_copy_product_alignment(copy, content)
    
    if result["aligned"]:
        return 10.0
    
    # Penaliza por issue
    critical_issues = len([i for i in result["issues"] if i["severity"] == "CRITICAL"])
    
    score = 10.0 - (critical_issues * 2.5)
    return max(0.0, score)
