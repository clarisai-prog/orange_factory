#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
src/validators/semantic_validator.py
Validação semântica completa com contagem, severidade e contexto.
"""

import re
from typing import Dict, List


class SemanticValidator:
    """
    Detecta contaminação semântica no conteúdo gerado.
    Fornece contagem, severidade e contexto das ocorrências.
    """
    
    # Regras de contaminação por domínio
    CONTAMINATION_RULES = {
        "brigadeiro": {
            "forbidden": [
                "sabonete", "cosmético", "risoto", "costelinha", "baião",
                "carne", "peixe", "salmão", "carpaccio", "restaurante",
                "churrasqueira", "camarão", "pizza", "lasanha", "macarrão"
            ],
            "expected": [
                "brigadeiro", "chocolate", "leite condensado", "cacau",
                "docinho", "gourmet", "forminha", "granulado", "enrolar"
            ]
        },
        "artesanato": {
            "forbidden": [
                "código", "programação", "software", "brigadeiro", "receita"
            ],
            "expected": [
                "artesanato", "crochê", "linha", "agulha", "ponto", "bordado"
            ]
        }
    }
    
    def validate(self, content: str, domain: str) -> Dict:
        """
        Valida conteúdo contra regras de contaminação do domínio.
        
        Args:
            content: Texto a validar
            domain: Domínio esperado (ex: "brigadeiro")
        
        Returns:
            dict com clean, issues, severity, context
        """
        content_lower = content.lower()
        
        # Busca regras para o domínio
        rules = self._find_rules(domain)
        if not rules:
            return {
                "clean": True,
                "issues": [],
                "severity": "NONE",
                "score": 10.0,
                "message": "Sem regras de contaminação definidas"
            }
        
        forbidden = rules["forbidden"]
        expected = rules["expected"]
        
        # Detecta palavras proibidas
        issues = []
        for keyword in forbidden:
            count = content_lower.count(keyword)
            if count > 0:
                # Extrai contexto (3 primeiras ocorrências)
                contexts = self._extract_contexts(content, keyword, max_contexts=3)
                
                severity = self._calculate_severity(count)
                
                issues.append({
                    "keyword": keyword,
                    "occurrences": count,
                    "severity": severity,
                    "contexts": contexts
                })
        
        # Verifica presença de keywords esperadas
        expected_count = sum(1 for kw in expected if kw in content_lower)
        expected_ratio = expected_count / len(expected) if expected else 1
        
        # Calcula score e severidade geral
        total_occurrences = sum(i["occurrences"] for i in issues)
        
        if total_occurrences == 0:
            overall_severity = "NONE"
            score = 10.0
        elif total_occurrences <= 2:
            overall_severity = "LOW"
            score = 8.0
        elif total_occurrences <= 5:
            overall_severity = "MEDIUM"
            score = 5.0
        elif total_occurrences <= 10:
            overall_severity = "HIGH"
            score = 2.0
        else:
            overall_severity = "CRITICAL"
            score = 0.0
        
        # Bonus por keywords esperadas
        score = min(10.0, score + (expected_ratio * 2))
        
        return {
            "clean": len(issues) == 0,
            "issues": issues,
            "severity": overall_severity,
            "score": round(score, 1),
            "total_contamination": total_occurrences,
            "expected_keywords_found": expected_count,
            "expected_keywords_total": len(expected),
            "message": self._format_message(issues, overall_severity)
        }
    
    def _find_rules(self, domain: str) -> Dict:
        """Encontra regras de contaminação para o domínio."""
        domain_lower = domain.lower()
        
        for key in self.CONTAMINATION_RULES:
            if key in domain_lower:
                return self.CONTAMINATION_RULES[key]
        
        return None
    
    def _extract_contexts(self, content: str, keyword: str, 
                          max_contexts: int = 3, window: int = 50) -> List[str]:
        """Extrai contexto ao redor das ocorrências da keyword."""
        contexts = []
        content_lower = content.lower()
        
        start = 0
        while len(contexts) < max_contexts:
            pos = content_lower.find(keyword, start)
            if pos == -1:
                break
            
            # Extrai janela de contexto
            ctx_start = max(0, pos - window)
            ctx_end = min(len(content), pos + len(keyword) + window)
            
            context = "..." + content[ctx_start:ctx_end] + "..."
            context = context.replace("\n", " ").strip()
            contexts.append(context)
            
            start = pos + 1
        
        return contexts
    
    def _calculate_severity(self, count: int) -> str:
        """Calcula severidade baseada na contagem."""
        if count >= 5:
            return "CRITICAL"
        elif count >= 3:
            return "HIGH"
        elif count >= 2:
            return "MEDIUM"
        else:
            return "LOW"
    
    def _format_message(self, issues: List[Dict], severity: str) -> str:
        """Formata mensagem resumida."""
        if not issues:
            return "✅ Conteúdo limpo, sem contaminação semântica"
        
        keywords = [i["keyword"] for i in issues[:3]]
        total = sum(i["occurrences"] for i in issues)
        
        return f"⚠️ {severity}: {total} ocorrências de {', '.join(keywords)}"
    
    def get_auto_fix_prompt(self, issues: List[Dict]) -> str:
        """Gera prompt para regenerar conteúdo sem contaminação."""
        if not issues:
            return ""
        
        keywords = [i["keyword"] for i in issues]
        
        return f"""
⚠️ ATENÇÃO: O conteúdo anterior continha palavras fora do contexto.

PROIBIDO mencionar: {', '.join(keywords)}

Reescreva focando APENAS no tema principal, sem mencionar assuntos não relacionados.
"""


# Teste unitário
if __name__ == "__main__":
    validator = SemanticValidator()
    
    # Teste com contaminação
    contaminated = """
    Brigadeiro de chocolate é delicioso.
    Você também pode fazer risoto de camarão.
    E uma boa costelinha ao molho.
    """
    
    result = validator.validate(contaminated, "brigadeiro")
    
    assert result["clean"] == False
    assert len(result["issues"]) >= 2
    assert result["severity"] in ["LOW", "MEDIUM", "HIGH", "CRITICAL"]
    
    print(result["message"])
    print(f"Score: {result['score']}/10")
    
    # Teste limpo
    clean = "Brigadeiro de chocolate com leite condensado é perfeito."
    result_clean = validator.validate(clean, "brigadeiro")
    
    assert result_clean["clean"] == True
    
    print("\n✅ SemanticValidator OK")
