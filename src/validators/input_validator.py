#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
src/validators/input_validator.py
Classifica tipo de produto e retorna regras de domínio obrigatórias.
"""

from enum import Enum
from typing import Dict, List


class ProductType(Enum):
    FOOD = "comida"
    CRAFT = "artesanato"
    DIGITAL = "digital"
    UNKNOWN = "desconhecido"


class ProductDomain:
    """Define keywords e regras de domínio por tipo de produto."""
    
    FOOD_KEYWORDS = [
        "brigadeiro", "bolo", "doce", "receita", "culinária", 
        "confeitaria", "salgado", "gourmet", "gastronomia"
    ]
    
    CRAFT_KEYWORDS = [
        "artesanato", "crochê", "costura", "bordado", "sabonete",
        "vela", "bijuteria", "patchwork", "tricô"
    ]
    
    DIGITAL_KEYWORDS = [
        "software", "marketing", "curso", "digital", "online",
        "ebook", "template", "planilha"
    ]
    
    REQUIRED_MODULES = {
        ProductType.FOOD: [
            {"keyword": "fundamento", "position": 1, "critical": False},
            {"keyword": "precificação", "position": 2, "critical": False},
            {"keyword": "embalagem", "position": 3, "critical": False},
            {"keyword": "receita", "position": 4, "critical": True},  # OBRIGATÓRIO
            {"keyword": "venda", "position": 5, "critical": False}
        ],
        ProductType.CRAFT: [
            {"keyword": "fundamento", "position": 1, "critical": False},
            {"keyword": "materiais", "position": 2, "critical": False},
            {"keyword": "técnicas", "position": 3, "critical": True},  # OBRIGATÓRIO
            {"keyword": "precificação", "position": 4, "critical": False},
            {"keyword": "venda", "position": 5, "critical": False}
        ],
        ProductType.DIGITAL: [
            {"keyword": "fundamento", "position": 1, "critical": False},
            {"keyword": "conteúdo", "position": 2, "critical": True},  # OBRIGATÓRIO
            {"keyword": "ferramentas", "position": 3, "critical": False},
            {"keyword": "monetização", "position": 4, "critical": False},
            {"keyword": "escalabilidade", "position": 5, "critical": False}
        ]
    }


class InputValidator:
    """Valida e classifica entrada do usuário."""
    
    def validate(self, user_input: str) -> Dict:
        """
        Valida entrada e retorna classificação + regras de domínio.
        
        Args:
            user_input: Texto de entrada do usuário (niche/tema do produto)
        
        Returns:
            dict com valid, product_type, domain_rules
        """
        if not user_input or len(user_input.strip()) < 5:
            return {
                "valid": False, 
                "errors": ["Entrada muito curta (mínimo 5 caracteres)"]
            }
        
        product_type = self._classify(user_input)
        domain_rules = ProductDomain.REQUIRED_MODULES.get(product_type, [])
        
        return {
            "valid": True,
            "product_type": product_type,
            "domain_rules": domain_rules,
            "enriched_input": user_input
        }
    
    def _classify(self, text: str) -> ProductType:
        """Classifica texto em tipo de produto."""
        text_lower = text.lower()
        
        # FOOD tem prioridade (mais específico)
        if any(kw in text_lower for kw in ProductDomain.FOOD_KEYWORDS):
            return ProductType.FOOD
        
        # CRAFT
        if any(kw in text_lower for kw in ProductDomain.CRAFT_KEYWORDS):
            return ProductType.CRAFT
        
        # DIGITAL
        if any(kw in text_lower for kw in ProductDomain.DIGITAL_KEYWORDS):
            return ProductType.DIGITAL
        
        return ProductType.UNKNOWN
    
    def get_critical_modules(self, product_type: ProductType) -> List[Dict]:
        """Retorna apenas módulos obrigatórios para o tipo."""
        rules = ProductDomain.REQUIRED_MODULES.get(product_type, [])
        return [r for r in rules if r.get("critical", False)]


# Teste unitário
if __name__ == "__main__":
    validator = InputValidator()
    
    # Teste FOOD
    result = validator.validate("Brigadeiros Gourmet para Renda Extra")
    assert result["valid"] == True
    assert result["product_type"] == ProductType.FOOD
    assert len(result["domain_rules"]) == 5
    
    # Teste CRAFT
    result = validator.validate("Artesanato em Crochê Lucrativo")
    assert result["product_type"] == ProductType.CRAFT
    
    # Teste entrada inválida
    result = validator.validate("abc")
    assert result["valid"] == False
    
    print("✅ InputValidator OK")
