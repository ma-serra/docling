"""
Conversor Unificado para RAG Jurídico

Este módulo fornece uma interface simplificada para converter diversos
formatos de documentos (PDF, DOCX, áudio, vídeo, etc.) para uso em sistemas
RAG jurídicos, mantendo a hierarquia de leis e cláusulas.

Características:
- Suporte a múltiplos formatos: PDF, MD, JSON, XML, CSV, DOC, DOCX
- Transcrição de áudio e vídeo
- Extração de hierarquia jurídica (leis, artigos, parágrafos, incisos, cláusulas)
- Regex otimizado para precisão jurídica
- Exportação para Markdown, JSON, HTML

Exemplo de uso:
    >>> from docling.legal_rag_converter import LegalRAGConverter
    >>>
    >>> converter = LegalRAGConverter(enable_legal_extraction=True)
    >>> result = converter.convert("lei_8112.pdf")
    >>> markdown = result.document.export_to_markdown()
    >>> print(markdown)
"""

import logging
import warnings
from pathlib import Path
from typing import Dict, List, Optional, Union

from docling.backend.audio_backend import AudioDocumentBackend
from docling.backend.video_backend import VideoDocumentBackend
from docling.datamodel.base_models import InputFormat
from docling.datamodel.document import ConversionResult
from docling.document_converter import (
    DocumentConverter,
    FormatOption,
    PdfFormatOption,
    WordFormatOption,
    ExcelFormatOption,
    PowerpointFormatOption,
    MarkdownFormatOption,
    HTMLFormatOption,
    CsvFormatOption,
)
from docling.pipeline.legal_pipeline import LegalPipeline, LegalPipelineOptions
from docling.pipeline.simple_pipeline import SimplePipeline
from docling.pipeline.standard_pdf_pipeline import StandardPdfPipeline
from docling.datamodel.pipeline_options import PipelineOptions

_log = logging.getLogger(__name__)


class AudioFormatOption(FormatOption):
    """Opção de formato para áudio."""
    pipeline_cls: type = SimplePipeline
    backend: type = AudioDocumentBackend


class VideoFormatOption(FormatOption):
    """Opção de formato para vídeo."""
    pipeline_cls: type = SimplePipeline
    backend: type = VideoDocumentBackend


class LegalRAGConverter:
    """
    Conversor unificado para RAG jurídico.

    Esta classe simplifica a conversão de documentos diversos para uso
    em sistemas de RAG jurídico, com extração automática de hierarquia
    legal e suporte a transcrição de áudio/vídeo.

    Args:
        enable_legal_extraction: Habilita extração de hierarquia jurídica (padrão: True)
        enable_audio: Habilita processamento de áudio (padrão: True)
        enable_video: Habilita processamento de vídeo (padrão: True)
        whisper_model: Modelo Whisper para transcrição ("tiny", "base", "small", "medium", "large")
        allowed_formats: Lista de formatos permitidos (None = todos)
        custom_format_options: Opções customizadas por formato
    """

    def __init__(
        self,
        enable_legal_extraction: bool = True,
        enable_audio: bool = True,
        enable_video: bool = True,
        whisper_model: str = "base",
        allowed_formats: Optional[List[InputFormat]] = None,
        custom_format_options: Optional[Dict[InputFormat, FormatOption]] = None,
    ):
        self.enable_legal_extraction = enable_legal_extraction
        self.enable_audio = enable_audio
        self.enable_video = enable_video
        self.whisper_model = whisper_model

        # Determina formatos permitidos
        if allowed_formats is None:
            allowed_formats = self._get_default_allowed_formats()

        # Configura opções de formato
        format_options = custom_format_options or {}

        # Adiciona pipeline jurídico para formatos de texto se habilitado
        if enable_legal_extraction:
            legal_pipeline_options = LegalPipelineOptions()

            # Formatos que se beneficiam de extração jurídica
            legal_formats = [
                InputFormat.PDF,
                InputFormat.DOCX,
                InputFormat.MD,
                InputFormat.HTML,
            ]

            for fmt in legal_formats:
                if fmt not in format_options:
                    if fmt == InputFormat.PDF:
                        format_options[fmt] = FormatOption(
                            pipeline_cls=LegalPipeline,
                            pipeline_options=legal_pipeline_options,
                            backend=PdfFormatOption().backend,
                        )
                    elif fmt == InputFormat.DOCX:
                        format_options[fmt] = FormatOption(
                            pipeline_cls=LegalPipeline,
                            pipeline_options=legal_pipeline_options,
                            backend=WordFormatOption().backend,
                        )
                    elif fmt == InputFormat.MD:
                        format_options[fmt] = FormatOption(
                            pipeline_cls=LegalPipeline,
                            pipeline_options=legal_pipeline_options,
                            backend=MarkdownFormatOption().backend,
                        )
                    elif fmt == InputFormat.HTML:
                        format_options[fmt] = FormatOption(
                            pipeline_cls=LegalPipeline,
                            pipeline_options=legal_pipeline_options,
                            backend=HTMLFormatOption().backend,
                        )

        # Adiciona backends de áudio e vídeo
        if enable_audio and InputFormat.AUDIO in allowed_formats:
            if InputFormat.AUDIO not in format_options:
                format_options[InputFormat.AUDIO] = AudioFormatOption()

        if enable_video and InputFormat.VIDEO in allowed_formats:
            if InputFormat.VIDEO not in format_options:
                format_options[InputFormat.VIDEO] = VideoFormatOption()

        # Cria conversor interno
        self.converter = DocumentConverter(
            allowed_formats=allowed_formats,
            format_options=format_options,
        )

        _log.info(
            f"LegalRAGConverter inicializado: "
            f"legal_extraction={enable_legal_extraction}, "
            f"audio={enable_audio}, video={enable_video}"
        )

    def _get_default_allowed_formats(self) -> List[InputFormat]:
        """Retorna lista de formatos permitidos por padrão."""
        formats = [
            InputFormat.PDF,
            InputFormat.DOCX,
            InputFormat.XLSX,
            InputFormat.PPTX,
            InputFormat.MD,
            InputFormat.HTML,
            InputFormat.CSV,
            InputFormat.JSON_DOCLING,
            InputFormat.XML_JATS,
        ]

        if self.enable_audio:
            formats.append(InputFormat.AUDIO)

        if self.enable_video:
            formats.append(InputFormat.VIDEO)

        return formats

    def convert(
        self,
        source: Union[Path, str],
        **kwargs
    ) -> ConversionResult:
        """
        Converte um documento para DoclingDocument.

        Args:
            source: Caminho ou URL do documento
            **kwargs: Argumentos adicionais para DocumentConverter.convert()

        Returns:
            ConversionResult com o documento convertido

        Example:
            >>> converter = LegalRAGConverter()
            >>> result = converter.convert("lei.pdf")
            >>> markdown = result.document.export_to_markdown()
        """
        _log.info(f"Convertendo documento: {source}")

        result = self.converter.convert(source, **kwargs)

        if result.status.name in ["SUCCESS", "PARTIAL_SUCCESS"]:
            _log.info(f"Conversão concluída com sucesso: {source}")
        else:
            _log.warning(f"Conversão falhou ou foi pulada: {source} - {result.status}")

        return result

    def convert_all(
        self,
        sources: List[Union[Path, str]],
        **kwargs
    ):
        """
        Converte múltiplos documentos.

        Args:
            sources: Lista de caminhos ou URLs
            **kwargs: Argumentos adicionais para DocumentConverter.convert_all()

        Yields:
            ConversionResult para cada documento

        Example:
            >>> converter = LegalRAGConverter()
            >>> files = ["lei1.pdf", "lei2.pdf", "audio.mp3"]
            >>> for result in converter.convert_all(files):
            ...     print(result.document.export_to_markdown())
        """
        _log.info(f"Convertendo {len(sources)} documentos")

        for result in self.converter.convert_all(sources, **kwargs):
            yield result

    def convert_to_markdown(
        self,
        source: Union[Path, str],
        **kwargs
    ) -> str:
        """
        Converte documento diretamente para Markdown.

        Args:
            source: Caminho ou URL do documento
            **kwargs: Argumentos adicionais

        Returns:
            String em formato Markdown

        Example:
            >>> converter = LegalRAGConverter()
            >>> markdown = converter.convert_to_markdown("contrato.pdf")
            >>> print(markdown)
        """
        result = self.convert(source, **kwargs)

        if result.document:
            return result.document.export_to_markdown()
        else:
            raise RuntimeError(f"Falha ao converter documento: {source}")

    def convert_to_json(
        self,
        source: Union[Path, str],
        **kwargs
    ) -> str:
        """
        Converte documento diretamente para JSON.

        Args:
            source: Caminho ou URL do documento
            **kwargs: Argumentos adicionais

        Returns:
            String em formato JSON

        Example:
            >>> converter = LegalRAGConverter()
            >>> json_str = converter.convert_to_json("lei.pdf")
            >>> import json
            >>> data = json.loads(json_str)
        """
        result = self.convert(source, **kwargs)

        if result.document:
            return result.document.export_to_json()
        else:
            raise RuntimeError(f"Falha ao converter documento: {source}")

    def convert_to_html(
        self,
        source: Union[Path, str],
        **kwargs
    ) -> str:
        """
        Converte documento diretamente para HTML.

        Args:
            source: Caminho ou URL do documento
            **kwargs: Argumentos adicionais

        Returns:
            String em formato HTML

        Example:
            >>> converter = LegalRAGConverter()
            >>> html = converter.convert_to_html("sentenca.pdf")
        """
        result = self.convert(source, **kwargs)

        if result.document:
            return result.document.export_to_html()
        else:
            raise RuntimeError(f"Falha ao converter documento: {source}")

    def extract_articles(self, source: Union[Path, str]) -> List[tuple[str, str]]:
        """
        Extrai apenas artigos de uma lei.

        Args:
            source: Caminho do documento legal

        Returns:
            Lista de tuplas (número_artigo, texto_artigo)

        Example:
            >>> converter = LegalRAGConverter()
            >>> articles = converter.extract_articles("lei_8112.pdf")
            >>> for num, text in articles:
            ...     print(f"Art. {num}: {text[:100]}...")
        """
        from docling.utils.legal_extractor import LegalHierarchyExtractor

        result = self.convert(source)
        if not result.document:
            return []

        text = result.document.export_to_text()

        extractor = LegalHierarchyExtractor()
        return extractor.extract_articles(text)

    def extract_clauses(self, source: Union[Path, str]) -> List[tuple[str, str]]:
        """
        Extrai apenas cláusulas de um contrato.

        Args:
            source: Caminho do contrato

        Returns:
            Lista de tuplas (número_cláusula, texto_cláusula)

        Example:
            >>> converter = LegalRAGConverter()
            >>> clauses = converter.extract_clauses("contrato.pdf")
            >>> for num, text in clauses:
            ...     print(f"Cláusula {num}: {text[:100]}...")
        """
        from docling.utils.legal_extractor import LegalHierarchyExtractor

        result = self.convert(source)
        if not result.document:
            return []

        text = result.document.export_to_text()

        extractor = LegalHierarchyExtractor()
        return extractor.extract_clauses(text)


# Função helper para uso rápido
def convert_legal_document(
    source: Union[Path, str],
    output_format: str = "markdown",
    enable_legal_extraction: bool = True,
) -> str:
    """
    Função helper para conversão rápida de documentos jurídicos.

    Args:
        source: Caminho ou URL do documento
        output_format: Formato de saída ("markdown", "json", "html")
        enable_legal_extraction: Se deve extrair hierarquia jurídica

    Returns:
        Documento convertido como string

    Example:
        >>> from docling.legal_rag_converter import convert_legal_document
        >>> markdown = convert_legal_document("lei.pdf", output_format="markdown")
        >>> print(markdown)
    """
    converter = LegalRAGConverter(enable_legal_extraction=enable_legal_extraction)

    if output_format.lower() == "markdown":
        return converter.convert_to_markdown(source)
    elif output_format.lower() == "json":
        return converter.convert_to_json(source)
    elif output_format.lower() == "html":
        return converter.convert_to_html(source)
    else:
        raise ValueError(f"Formato não suportado: {output_format}")
