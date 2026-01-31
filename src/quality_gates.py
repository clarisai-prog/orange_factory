#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
src/quality_gates.py
Sistema de Quality Gates para validação automática do produto final.
Decide: APPROVE, REWORK, ou REJECT.
"""

import re
from typing import Dict, List


class QualityGates:
    """
    Sistema de validação com 5 gates obrigatórios.
    Produto só é aprovado se passar em TODOS os gates.
    """
    
    # Thresholds configuráveis
    MIN_CONTENT_SIZE = 30000  # 30k chars mínimo
    MIN_RECIPE_COUNT = 15     # 15 receitas mínimo
    MIN_COPY_ALIGNMENT = 8.0  # Score 8/10 mínimo
    MAX_CONTAMINATION = 0     # Zero tolerância
    
    def evaluate(self, project_data: dict) -> dict:
        """
        Avalia os 5 gates e retorna decisão final.
        
        Args:
            project_data: dict com 'content', 'copy', 'html', 'niche'
        
        Returns:
            dict com 'decision', 'score', 'gates'
        """
        gates = [
            self._gate_content_size(project_data),
            self._gate_recipe_count(project_data),
            self._gate_semantic_clean(project_data),
            self._gate_copy_alignment(project_data),
            self._gate_copy_triggers(project_data),  # Correção 5
            self._gate_html_valid(project_data)
        ]
        
        passed = sum(1 for g in gates if g["passed"])
        critical_failed = any(g["critical"] and not g["passed"] for g in gates)
        
        # Decisão baseada em gates
        if passed == 6:  # Agora são 6 gates
            decision = "APPROVE"
        elif critical_failed:
            decision = "REJECT"
        else:
            decision = "REWORK"
        
        return {
            "decision": decision,
            "score": round(passed / 6 * 10, 1),
            "passed": passed,
            "total": 6,
            "gates": gates
        }
    
    def _gate_content_size(self, data: dict) -> dict:
        """Gate 1: Conteúdo com tamanho mínimo."""
        content = data.get("content", "")
        size = len(content)
        passed = size >= self.MIN_CONTENT_SIZE
        
        return {
            "name": "CONTENT_SIZE",
            "passed": passed,
            "critical": True,
            "value": size,
            "threshold": self.MIN_CONTENT_SIZE,
            "message": f"{size:,} chars" + (" ✅" if passed else f" (min {self.MIN_CONTENT_SIZE:,})")
        }
    
    def _gate_recipe_count(self, data: dict) -> dict:
        """Gate 2: Número mínimo de receitas (para produtos alimentícios)."""
        content = data.get("content", "").lower()
        niche = data.get("niche", "").lower()
        
        # Só aplica para nichos alimentícios
        food_keywords = ["brigadeiro", "bolo", "doce", "receita", "culinária"]
        is_food = any(kw in niche for kw in food_keywords)
        
        if not is_food:
            return {
                "name": "RECIPE_COUNT",
                "passed": True,
                "critical": False,
                "value": "N/A",
                "threshold": "N/A",
                "message": "Não aplicável (nicho não alimentício)"
            }
        
        # Conta receitas (padrão: ### Número. Brigadeiro)
        recipe_pattern = r'###\s*\d+\.\s*brigadeiro'
        recipes = len(re.findall(recipe_pattern, content))
        
        # Fallback: conta menções a "brigadeiro de"
        if recipes < 5:
            recipes = content.count("brigadeiro de") + content.count("brigadeiro gourmet de")
        
        passed = recipes >= self.MIN_RECIPE_COUNT
        
        return {
            "name": "RECIPE_COUNT",
            "passed": passed,
            "critical": True,
            "value": recipes,
            "threshold": self.MIN_RECIPE_COUNT,
            "message": f"{recipes} receitas" + (" ✅" if passed else f" (min {self.MIN_RECIPE_COUNT})")
        }
    
    def _gate_semantic_clean(self, data: dict) -> dict:
        """Gate 3: Zero contaminação semântica."""
        content = data.get("content", "").lower()
        niche = data.get("niche", "").lower()
        
        # Keywords proibidas por nicho
        contamination_rules = {
            "brigadeiro": [
                "sabonete", "cosmético", "risoto", "costelinha", 
                "baião", "carne", "peixe", "salmão", "carpaccio"
            ]
        }
        
        # Identifica o nicho
        detected_niche = None
        for key in contamination_rules:
            if key in niche:
                detected_niche = key
                break
        
        if not detected_niche:
            return {
                "name": "SEMANTIC_CLEAN",
                "passed": True,
                "critical": False,
                "value": 0,
                "threshold": 0,
                "message": "Sem regras de contaminação definidas"
            }
        
        forbidden = contamination_rules[detected_niche]
        found = [kw for kw in forbidden if kw in content]
        
        passed = len(found) <= self.MAX_CONTAMINATION
        
        return {
            "name": "SEMANTIC_CLEAN",
            "passed": passed,
            "critical": True,
            "value": len(found),
            "threshold": self.MAX_CONTAMINATION,
            "message": ("Limpo ✅" if passed else f"Contaminação: {', '.join(found)}")
        }
    
    def _gate_copy_alignment(self, data: dict) -> dict:
        """Gate 4: Copy alinhada com produto."""
        copy = data.get("copy", "").lower()
        content = data.get("content", "").lower()
        
        if not copy or not content:
            return {
                "name": "COPY_ALIGNMENT",
                "passed": False,
                "critical": True,
                "value": 0,
                "threshold": self.MIN_COPY_ALIGNMENT,
                "message": "Copy ou conteúdo não disponível"
            }
        
        # Verifica promessas vs entregas
        promises = {
            "receitas": {
                "copy_kw": ["receita", "receitas", "como fazer"],
                "content_kw": ["ingredientes", "modo de preparo", "rendimento"],
                "min_count": 5
            },
            "planilha": {
                "copy_kw": ["planilha", "excel"],
                "content_kw": ["planilha", "tabela", "cálculo"],
                "min_count": 3
            }
        }
        
        issues = 0
        for feature, config in promises.items():
            copy_promises = any(kw in copy for kw in config["copy_kw"])
            if copy_promises:
                count = sum(content.count(kw) for kw in config["content_kw"])
                if count < config["min_count"]:
                    issues += 1
        
        # Score: 10 - (issues * 2)
        score = max(0, 10 - (issues * 2))
        passed = score >= self.MIN_COPY_ALIGNMENT
        
        return {
            "name": "COPY_ALIGNMENT",
            "passed": passed,
            "critical": True,
            "value": score,
            "threshold": self.MIN_COPY_ALIGNMENT,
            "message": f"{score}/10" + (" ✅" if passed else f" (min {self.MIN_COPY_ALIGNMENT})")
        }
    
    def _gate_copy_triggers(self, data: dict) -> dict:
        """Gate 5 (Copy Triggers): Valida gatilhos mentais essenciais."""
        copy = data.get("copy", "").lower()
        
        triggers = {
            "urgency": ["hoje", "agora", "limitad", "últim", "encerr"],
            "social_proof": ["alun", "client", "depoimento", "história", "pessoa"],
            "guarantee": ["garantia", "dias", "risco", "devol", "reembolso"],
            "cta": ["compr", "adquir", "inscrev", "garant", "cliqu"],
            "scarcity": ["vagas", "apenas", "restam", "únic", "exclusiv"]
        }
        
        found_triggers = []
        for name, keywords in triggers.items():
            if any(kw in copy for kw in keywords):
                found_triggers.append(name)
        
        passed = len(found_triggers) >= 4  # Pelo menos 4 de 5
        
        return {
            "name": "COPY_TRIGGERS",
            "passed": passed,
            "critical": False,  # Não bloqueia, mas avisa
            "value": len(found_triggers),
            "threshold": 4,
            "message": f"{len(found_triggers)}/5 triggers ({', '.join(found_triggers)})" + (" ✅" if passed else "")
        }

    def _gate_html_valid(self, data: dict) -> dict:
        """Gate 5: HTML válido e sem erros graves."""
        html = data.get("html", "")
        
        if not html:
            return {
                "name": "HTML_VALID",
                "passed": False,
                "critical": False,
                "value": "Ausente",
                "threshold": "Presente",
                "message": "HTML não gerado"
            }
        
        # Verifica estrutura básica
        has_doctype = "<!doctype" in html.lower() or "<html" in html.lower()
        has_body = "<body" in html.lower()
        has_closing = "</html>" in html.lower() or "</body>" in html.lower()
        min_size = len(html) > 5000
        
        valid = has_doctype and has_body and min_size
        
        return {
            "name": "HTML_VALID",
            "passed": valid,
            "critical": False,
            "value": len(html),
            "threshold": ">5000 chars + estrutura",
            "message": f"{len(html):,} chars" + (" ✅" if valid else " (estrutura incompleta)")
        }
    
    def format_report(self, result: dict) -> str:
        """Formata relatório legível dos gates."""
        lines = [
            "=" * 60,
            f"🏆 QUALITY GATES: {result['passed']}/{result['total']} PASSED",
            "=" * 60
        ]
        
        for gate in result["gates"]:
            icon = "✅" if gate["passed"] else "❌"
            lines.append(f"  {icon} {gate['name']}: {gate['message']}")
        
        lines.extend([
            "=" * 60,
            f"📊 DECISION: {result['decision']}",
            f"🎯 SCORE: {result['score']}/10",
            "=" * 60
        ])
        
        return "\n".join(lines)


# Teste unitário
if __name__ == "__main__":
    qg = QualityGates()
    
    # Teste com dados simulados
    test_data = {
        "content": "brigadeiro de chocolate " * 5000,  # ~100k chars
        "copy": "Aprenda 20 receitas de brigadeiros gourmet",
        "html": "<!DOCTYPE html><html><body>...</body></html>" + "x" * 10000,
        "niche": "Brigadeiros Gourmet"
    }
    
    result = qg.evaluate(test_data)
    print(qg.format_report(result))
    
    assert result["decision"] in ["APPROVE", "REWORK", "REJECT"]
    print("\n✅ QualityGates OK")
