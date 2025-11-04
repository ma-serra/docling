"""
Pipeline especializado para processamento de documentos jurídicos.

Este pipeline estende o SimplePipeline e adiciona:
- Extração de hierarquia jurídica (leis, artigos, parágrafos, incisos, etc.)
- Anotação de elementos jurídicos no documento
- Metadados específicos para RAG jurídico
"""
import logging
from typing import Optional

from docling_core.types.doc import DocItemLabel, DoclingDocument, GroupLabel

from docling.backend.abstract_backend import DeclarativeDocumentBackend
from docling.datamodel.base_models import ConversionStatus
from docling.datamodel.document import ConversionResult
from docling.datamodel.pipeline_options import PipelineOptions
from docling.pipeline.simple_pipeline import SimplePipeline
from docling.utils.legal_extractor import (
    LegalElement,
    LegalElementType,
    LegalHierarchyExtractor,
)
from docling.utils.profiling import ProfilingScope, TimeRecorder

_log = logging.getLogger(__name__)


class LegalPipeline(SimplePipeline):
    """
    Pipeline especializado para documentos jurídicos.

    Extrai e estrutura elementos legais como artigos, parágrafos,
    incisos, cláusulas, etc., mantendo a hierarquia correta.
    """

    def __init__(self, pipeline_options: PipelineOptions):
        super().__init__(pipeline_options)
        self.extractor = LegalHierarchyExtractor()
        self.extract_hierarchy = True  # Pode ser configurado via options

    def _build_document(self, conv_res: ConversionResult) -> ConversionResult:
        """Constrói o documento usando o backend e extrai hierarquia jurídica."""

        # Primeiro constrói o documento normalmente
        conv_res = super()._build_document(conv_res)

        # Depois enriquece com estrutura jurídica
        if self.extract_hierarchy and conv_res.document:
            conv_res = self._extract_legal_hierarchy(conv_res)

        return conv_res

    def _extract_legal_hierarchy(self, conv_res: ConversionResult) -> ConversionResult:
        """Extrai e adiciona hierarquia jurídica ao documento."""

        with TimeRecorder(conv_res, "legal_extraction", scope=ProfilingScope.DOCUMENT):
            try:
                # Exporta documento para texto simples
                full_text = conv_res.document.export_to_text()

                # Extrai elementos jurídicos
                legal_elements = self.extractor.extract(full_text)

                _log.info(f"Extraídos {len(legal_elements)} elementos jurídicos raiz")

                # Adiciona metadados ao documento
                if legal_elements:
                    self._add_legal_structure(conv_res.document, legal_elements)

            except Exception as e:
                _log.error(f"Erro ao extrair hierarquia jurídica: {e}")
                # Não falha o documento inteiro por erro na extração

        return conv_res

    def _add_legal_structure(
        self,
        doc: DoclingDocument,
        elements: list[LegalElement],
        parent=None
    ):
        """
        Adiciona estrutura jurídica ao DoclingDocument.

        Cria grupos e itens hierárquicos que representam
        a estrutura legal extraída.
        """

        for element in elements:
            # Mapeia tipo de elemento para label do Docling
            label = self._map_element_to_label(element.element_type)

            # Cria texto formatado
            if element.number:
                title = f"{element.element_type.value.title()} {element.number}"
            else:
                title = element.element_type.value.title()

            # Se tem filhos, cria como grupo
            if element.children:
                # Adiciona cabeçalho do grupo
                group_parent = doc.add_text(
                    label=label,
                    text=title,
                    parent=parent
                )

                # Adiciona conteúdo do elemento
                if element.text:
                    doc.add_text(
                        label=DocItemLabel.PARAGRAPH,
                        text=element.text,
                        parent=group_parent
                    )

                # Adiciona filhos recursivamente
                self._add_legal_structure(doc, element.children, parent=group_parent)

            else:
                # Elemento folha - adiciona diretamente
                full_text = f"{title}\n{element.text}" if element.number else element.text

                doc.add_text(
                    label=label,
                    text=full_text.strip(),
                    parent=parent
                )

    def _map_element_to_label(self, element_type: LegalElementType) -> DocItemLabel:
        """Mapeia tipos de elementos jurídicos para labels do Docling."""

        mapping = {
            LegalElementType.LEI: DocItemLabel.TITLE,
            LegalElementType.DECRETO: DocItemLabel.TITLE,
            LegalElementType.PORTARIA: DocItemLabel.TITLE,
            LegalElementType.RESOLUCAO: DocItemLabel.TITLE,
            LegalElementType.MEDIDA_PROVISORIA: DocItemLabel.TITLE,
            LegalElementType.TITULO: DocItemLabel.SECTION_HEADER,
            LegalElementType.CAPITULO: DocItemLabel.SECTION_HEADER,
            LegalElementType.SECAO: DocItemLabel.SECTION_HEADER,
            LegalElementType.ARTIGO: DocItemLabel.PARAGRAPH,
            LegalElementType.PARAGRAFO: DocItemLabel.PARAGRAPH,
            LegalElementType.INCISO: DocItemLabel.LIST_ITEM,
            LegalElementType.ALINEA: DocItemLabel.LIST_ITEM,
            LegalElementType.ITEM: DocItemLabel.LIST_ITEM,
            LegalElementType.CLAUSULA: DocItemLabel.PARAGRAPH,
            LegalElementType.SUBCLAUSULA: DocItemLabel.PARAGRAPH,
        }

        return mapping.get(element_type, DocItemLabel.PARAGRAPH)

    @classmethod
    def get_default_options(cls) -> PipelineOptions:
        """Retorna opções padrão para o pipeline jurídico."""
        return PipelineOptions()


class LegalPipelineOptions(PipelineOptions):
    """Opções específicas para o pipeline jurídico."""

    extract_hierarchy: bool = True
    """Se deve extrair hierarquia de elementos jurídicos."""

    preserve_original_structure: bool = True
    """Se deve preservar estrutura original além da hierarquia extraída."""

    extract_articles_only: bool = False
    """Se deve extrair apenas artigos (mais rápido)."""

    extract_clauses_only: bool = False
    """Se deve extrair apenas cláusulas contratuais (mais rápido)."""
