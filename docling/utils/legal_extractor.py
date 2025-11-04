"""
Extrator de hierarquia jurídica para documentos legais brasileiros.

Este módulo identifica e estrutura elementos de documentos jurídicos como:
- Leis, Decretos, Portarias
- Artigos, Parágrafos, Incisos, Alíneas
- Capítulos, Seções, Títulos
- Cláusulas contratuais
"""
import logging
import re
from dataclasses import dataclass
from enum import Enum
from typing import List, Optional, Tuple

_log = logging.getLogger(__name__)


class LegalElementType(str, Enum):
    """Tipos de elementos jurídicos."""
    LEI = "lei"
    DECRETO = "decreto"
    PORTARIA = "portaria"
    RESOLUCAO = "resolucao"
    MEDIDA_PROVISORIA = "medida_provisoria"
    TITULO = "titulo"
    CAPITULO = "capitulo"
    SECAO = "secao"
    ARTIGO = "artigo"
    PARAGRAFO = "paragrafo"
    INCISO = "inciso"
    ALINEA = "alinea"
    ITEM = "item"
    CLAUSULA = "clausula"
    SUBCLAUSULA = "subclausula"


@dataclass
class LegalElement:
    """Representa um elemento jurídico extraído."""
    element_type: LegalElementType
    number: Optional[str]
    text: str
    level: int  # Nível hierárquico (0=documento, 1=título, 2=capítulo, etc.)
    start_pos: int
    end_pos: int
    parent: Optional['LegalElement'] = None
    children: List['LegalElement'] = None

    def __post_init__(self):
        if self.children is None:
            self.children = []


class LegalHierarchyExtractor:
    """Extrator de hierarquia de documentos jurídicos."""

    # Padrões regex para identificar elementos jurídicos
    PATTERNS = {
        # Leis e normas
        LegalElementType.LEI: [
            r'(?:LEI\s+N[ºª°]?\s*[\d\.]+(?:/\d{4})?)',
            r'(?:Lei\s+(?:Federal|Estadual|Municipal)?\s*n[ºª°]?\s*[\d\.]+(?:/\d{4})?)',
        ],
        LegalElementType.DECRETO: [
            r'(?:DECRETO\s+N[ºª°]?\s*[\d\.]+(?:/\d{4})?)',
            r'(?:Decreto\s+n[ºª°]?\s*[\d\.]+(?:/\d{4})?)',
        ],
        LegalElementType.PORTARIA: [
            r'(?:PORTARIA\s+N[ºª°]?\s*[\d\.]+(?:/\d{4})?)',
            r'(?:Portaria\s+n[ºª°]?\s*[\d\.]+(?:/\d{4})?)',
        ],
        LegalElementType.RESOLUCAO: [
            r'(?:RESOLUÇÃO\s+N[ºª°]?\s*[\d\.]+(?:/\d{4})?)',
            r'(?:Resolução\s+n[ºª°]?\s*[\d\.]+(?:/\d{4})?)',
        ],
        LegalElementType.MEDIDA_PROVISORIA: [
            r'(?:MEDIDA\s+PROVISÓRIA\s+N[ºª°]?\s*[\d\.]+(?:/\d{4})?)',
            r'(?:Medida\s+Provisória\s+n[ºª°]?\s*[\d\.]+(?:/\d{4})?)',
        ],
        # Estrutura interna
        LegalElementType.TITULO: [
            r'(?:TÍTULO\s+([IVXLCDM]+|[\dº]+)[\s\-–—]+(.+?)(?:\n|$))',
            r'(?:Título\s+([IVXLCDM]+|[\dº]+)[\s\-–—]+(.+?)(?:\n|$))',
        ],
        LegalElementType.CAPITULO: [
            r'(?:CAPÍTULO\s+([IVXLCDM]+|[\dº]+)[\s\-–—]+(.+?)(?:\n|$))',
            r'(?:Capítulo\s+([IVXLCDM]+|[\dº]+)[\s\-–—]+(.+?)(?:\n|$))',
        ],
        LegalElementType.SECAO: [
            r'(?:SEÇÃO\s+([IVXLCDM]+|[\dº]+)[\s\-–—]+(.+?)(?:\n|$))',
            r'(?:Seção\s+([IVXLCDM]+|[\dº]+)[\s\-–—]+(.+?)(?:\n|$))',
        ],
        LegalElementType.ARTIGO: [
            r'(?:Art\.?\s*(\d+)[ºª°]?[\.\-–—]?\s*(.+?)(?=(?:\n\s*(?:Art\.|§|[IVXLCDM]+\s*[-–—]|$))|\Z))',
            r'(?:Artigo\s+(\d+)[ºª°]?[\.\-–—]?\s*(.+?)(?=(?:\n\s*(?:Art\.|§|Artigo\s+\d))|\Z))',
        ],
        LegalElementType.PARAGRAFO: [
            r'(?:§\s*(\d+)[ºª°]?[\.\-–—]?\s*(.+?)(?=(?:\n\s*(?:§|Art\.|[IVXLCDM]+\s*[-–—]))|\Z))',
            r'(?:Parágrafo\s+(?:único|(\d+)[ºª°]?)[\.\-–—]?\s*(.+?)(?=(?:\n\s*(?:§|Art\.))|\Z))',
        ],
        LegalElementType.INCISO: [
            r'(?:^|\n)\s*([IVXLCDM]+)\s*[\.\-–—]\s*(.+?)(?=(?:\n\s*(?:[IVXLCDM]+\s*[-–—]|[a-z]\)|§|Art\.))|\Z)',
        ],
        LegalElementType.ALINEA: [
            r'(?:^|\n)\s*([a-z])\)\s*(.+?)(?=(?:\n\s*(?:[a-z]\)|[0-9]+\.|[IVXLCDM]+\s*[-–—]|§|Art\.))|\Z)',
        ],
        LegalElementType.ITEM: [
            r'(?:^|\n)\s*(\d+)\.\s*(.+?)(?=(?:\n\s*(?:\d+\.|[a-z]\)|§|Art\.))|\Z)',
        ],
        # Cláusulas contratuais
        LegalElementType.CLAUSULA: [
            r'(?:CLÁUSULA\s+(\d+)[ªº]?[\.\-–—]\s*(.+?)(?=(?:\n\s*CLÁUSULA\s+\d))|\Z)',
            r'(?:Cláusula\s+(\d+)[ªº]?[\.\-–—]\s*(.+?)(?=(?:\n\s*Cláusula\s+\d))|\Z)',
        ],
        LegalElementType.SUBCLAUSULA: [
            r'(?:(\d+\.\d+)[\.\-–—]\s*(.+?)(?=(?:\n\s*\d+\.\d+[\.\-]))|\Z)',
        ],
    }

    # Hierarquia de níveis (quanto menor, mais alto na hierarquia)
    HIERARCHY_LEVELS = {
        LegalElementType.LEI: 0,
        LegalElementType.DECRETO: 0,
        LegalElementType.PORTARIA: 0,
        LegalElementType.RESOLUCAO: 0,
        LegalElementType.MEDIDA_PROVISORIA: 0,
        LegalElementType.TITULO: 1,
        LegalElementType.CAPITULO: 2,
        LegalElementType.SECAO: 3,
        LegalElementType.ARTIGO: 4,
        LegalElementType.PARAGRAFO: 5,
        LegalElementType.INCISO: 6,
        LegalElementType.ALINEA: 7,
        LegalElementType.ITEM: 8,
        LegalElementType.CLAUSULA: 4,
        LegalElementType.SUBCLAUSULA: 5,
    }

    def __init__(self):
        """Inicializa o extrator."""
        self.compiled_patterns = self._compile_patterns()

    def _compile_patterns(self) -> dict:
        """Compila os padrões regex para melhor performance."""
        compiled = {}
        for element_type, patterns in self.PATTERNS.items():
            compiled[element_type] = [
                re.compile(pattern, re.MULTILINE | re.DOTALL | re.IGNORECASE)
                for pattern in patterns
            ]
        return compiled

    def extract(self, text: str) -> List[LegalElement]:
        """
        Extrai elementos jurídicos do texto.

        Args:
            text: Texto do documento jurídico

        Returns:
            Lista de elementos jurídicos extraídos e estruturados hierarquicamente
        """
        elements: List[Tuple[LegalElement, int]] = []

        # Extrai todos os elementos
        for element_type, patterns in self.compiled_patterns.items():
            for pattern in patterns:
                for match in pattern.finditer(text):
                    element = self._create_element(
                        element_type=element_type,
                        match=match,
                        text=text
                    )
                    if element:
                        elements.append((element, element.start_pos))

        # Ordena por posição no texto
        elements.sort(key=lambda x: x[1])

        # Remove duplicatas (mesmo elemento detectado por múltiplos padrões)
        unique_elements = self._remove_duplicates([e[0] for e in elements])

        # Constrói hierarquia
        root_elements = self._build_hierarchy(unique_elements)

        return root_elements

    def _create_element(
        self,
        element_type: LegalElementType,
        match: re.Match,
        text: str
    ) -> Optional[LegalElement]:
        """Cria um elemento jurídico a partir de um match regex."""
        try:
            groups = match.groups()

            # Extrai número e texto dependendo do tipo
            if element_type in [LegalElementType.LEI, LegalElementType.DECRETO,
                              LegalElementType.PORTARIA, LegalElementType.RESOLUCAO,
                              LegalElementType.MEDIDA_PROVISORIA]:
                number = None
                element_text = match.group(0)
            elif len(groups) >= 2:
                number = groups[0] if groups[0] else None
                element_text = groups[1] if len(groups) > 1 else match.group(0)
            else:
                number = None
                element_text = match.group(0)

            return LegalElement(
                element_type=element_type,
                number=number,
                text=element_text.strip() if element_text else "",
                level=self.HIERARCHY_LEVELS.get(element_type, 99),
                start_pos=match.start(),
                end_pos=match.end()
            )
        except Exception as e:
            _log.warning(f"Erro ao criar elemento {element_type}: {e}")
            return None

    def _remove_duplicates(self, elements: List[LegalElement]) -> List[LegalElement]:
        """Remove elementos duplicados (mesmo elemento detectado por múltiplos padrões)."""
        unique = []
        seen_ranges = set()

        for elem in elements:
            # Considera duplicado se está na mesma posição (+/- 10 caracteres)
            range_key = (elem.element_type, elem.start_pos // 10)

            if range_key not in seen_ranges:
                seen_ranges.add(range_key)
                unique.append(elem)

        return unique

    def _build_hierarchy(self, elements: List[LegalElement]) -> List[LegalElement]:
        """Constrói a hierarquia pai-filho entre os elementos."""
        if not elements:
            return []

        # Stack para manter o caminho atual na hierarquia
        stack: List[LegalElement] = []
        roots: List[LegalElement] = []

        for element in elements:
            # Remove da stack elementos de nível maior ou igual
            while stack and stack[-1].level >= element.level:
                stack.pop()

            # Se há um pai na stack, adiciona como filho
            if stack:
                parent = stack[-1]
                element.parent = parent
                parent.children.append(element)
            else:
                # É um elemento raiz
                roots.append(element)

            # Adiciona à stack
            stack.append(element)

        return roots

    def extract_articles(self, text: str) -> List[Tuple[str, str]]:
        """
        Extrai apenas artigos de forma simplificada.

        Args:
            text: Texto do documento

        Returns:
            Lista de tuplas (número_artigo, texto_artigo)
        """
        articles = []

        for pattern in self.compiled_patterns.get(LegalElementType.ARTIGO, []):
            for match in pattern.finditer(text):
                groups = match.groups()
                if len(groups) >= 2:
                    article_num = groups[0] if groups[0] else "?"
                    article_text = groups[1] if groups[1] else match.group(0)
                    articles.append((article_num, article_text.strip()))

        return articles

    def extract_clauses(self, text: str) -> List[Tuple[str, str]]:
        """
        Extrai apenas cláusulas contratuais.

        Args:
            text: Texto do contrato

        Returns:
            Lista de tuplas (número_clausula, texto_clausula)
        """
        clauses = []

        for pattern in self.compiled_patterns.get(LegalElementType.CLAUSULA, []):
            for match in pattern.finditer(text):
                groups = match.groups()
                if len(groups) >= 2:
                    clause_num = groups[0] if groups[0] else "?"
                    clause_text = groups[1] if groups[1] else match.group(0)
                    clauses.append((clause_num, clause_text.strip()))

        return clauses


def format_hierarchy(elements: List[LegalElement], indent: int = 0) -> str:
    """
    Formata a hierarquia de elementos jurídicos como string.

    Args:
        elements: Lista de elementos raiz
        indent: Nível de indentação

    Returns:
        String formatada com a hierarquia
    """
    result = []

    for elem in elements:
        prefix = "  " * indent
        number_str = f" {elem.number}" if elem.number else ""
        text_preview = elem.text[:80] + "..." if len(elem.text) > 80 else elem.text
        result.append(f"{prefix}{elem.element_type.value.upper()}{number_str}: {text_preview}")

        if elem.children:
            result.append(format_hierarchy(elem.children, indent + 1))

    return "\n".join(result)
