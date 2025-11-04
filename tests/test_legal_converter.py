"""
Testes para o Legal RAG Converter

Execute com:
    pytest tests/test_legal_converter.py
ou
    python -m pytest tests/test_legal_converter.py -v
"""

import pytest
from pathlib import Path
from unittest.mock import Mock, patch

from docling.legal_rag_converter import LegalRAGConverter, convert_legal_document
from docling.utils.legal_extractor import (
    LegalHierarchyExtractor,
    LegalElementType,
    LegalElement,
)


class TestLegalHierarchyExtractor:
    """Testes para o extrator de hierarquia jurídica."""

    def test_extract_article_basic(self):
        """Testa extração básica de artigos."""
        text = """
        Art. 1º Este documento contém artigos.
        Art. 2º Este é o segundo artigo.
        """

        extractor = LegalHierarchyExtractor()
        elements = extractor.extract(text)

        # Deve extrair pelo menos 2 artigos
        articles = [e for e in elements if e.element_type == LegalElementType.ARTIGO]
        assert len(articles) >= 2

    def test_extract_lei(self):
        """Testa extração de identificação de lei."""
        text = "LEI Nº 8.112/1990"

        extractor = LegalHierarchyExtractor()
        elements = extractor.extract(text)

        # Deve identificar a lei
        leis = [e for e in elements if e.element_type == LegalElementType.LEI]
        assert len(leis) >= 1

    def test_extract_clausula(self):
        """Testa extração de cláusulas contratuais."""
        text = """
        CLÁUSULA 1ª - DO OBJETO
        Este contrato tem por objeto...

        CLÁUSULA 2ª - DO PAGAMENTO
        O pagamento será efetuado...
        """

        extractor = LegalHierarchyExtractor()
        clauses = extractor.extract_clauses(text)

        assert len(clauses) >= 2
        assert "1" in [c[0] for c in clauses]
        assert "2" in [c[0] for c in clauses]

    def test_hierarchy_levels(self):
        """Testa se os níveis hierárquicos estão corretos."""
        extractor = LegalHierarchyExtractor()

        assert extractor.HIERARCHY_LEVELS[LegalElementType.LEI] < \
               extractor.HIERARCHY_LEVELS[LegalElementType.TITULO]
        assert extractor.HIERARCHY_LEVELS[LegalElementType.TITULO] < \
               extractor.HIERARCHY_LEVELS[LegalElementType.ARTIGO]
        assert extractor.HIERARCHY_LEVELS[LegalElementType.ARTIGO] < \
               extractor.HIERARCHY_LEVELS[LegalElementType.PARAGRAFO]

    def test_extract_inciso(self):
        """Testa extração de incisos."""
        text = """
        Art. 5º São direitos:
        I - direito um;
        II - direito dois;
        III - direito três.
        """

        extractor = LegalHierarchyExtractor()
        elements = extractor.extract(text)

        incisos = [e for e in elements if e.element_type == LegalElementType.INCISO]
        assert len(incisos) >= 3


class TestLegalRAGConverter:
    """Testes para o conversor RAG jurídico."""

    def test_converter_initialization(self):
        """Testa inicialização do conversor."""
        converter = LegalRAGConverter()

        assert converter is not None
        assert converter.enable_legal_extraction is True
        assert converter.converter is not None

    def test_converter_with_custom_options(self):
        """Testa conversor com opções customizadas."""
        converter = LegalRAGConverter(
            enable_legal_extraction=False,
            enable_audio=False,
            enable_video=False,
        )

        assert converter.enable_legal_extraction is False
        assert converter.enable_audio is False
        assert converter.enable_video is False

    def test_converter_allowed_formats(self):
        """Testa formatos permitidos."""
        from docling.datamodel.base_models import InputFormat

        converter = LegalRAGConverter(
            allowed_formats=[InputFormat.PDF, InputFormat.DOCX]
        )

        assert len(converter.converter.allowed_formats) == 2
        assert InputFormat.PDF in converter.converter.allowed_formats
        assert InputFormat.DOCX in converter.converter.allowed_formats

    @patch('docling.legal_rag_converter.DocumentConverter')
    def test_convert_mock(self, mock_converter_class):
        """Testa conversão com mock."""
        # Configura mock
        mock_converter = Mock()
        mock_result = Mock()
        mock_result.status.name = "SUCCESS"
        mock_result.document = Mock()
        mock_result.document.export_to_markdown.return_value = "# Test"

        mock_converter.convert.return_value = mock_result
        mock_converter_class.return_value = mock_converter

        # Testa conversão
        converter = LegalRAGConverter()
        result = converter.convert("test.pdf")

        assert result is not None
        assert result.status.name == "SUCCESS"


class TestConvertLegalDocument:
    """Testes para a função helper."""

    @patch('docling.legal_rag_converter.LegalRAGConverter')
    def test_convert_to_markdown(self, mock_converter_class):
        """Testa conversão para markdown."""
        mock_converter = Mock()
        mock_converter.convert_to_markdown.return_value = "# Test Document"
        mock_converter_class.return_value = mock_converter

        result = convert_legal_document("test.pdf", output_format="markdown")

        assert result == "# Test Document"
        mock_converter.convert_to_markdown.assert_called_once()

    @patch('docling.legal_rag_converter.LegalRAGConverter')
    def test_convert_to_json(self, mock_converter_class):
        """Testa conversão para JSON."""
        mock_converter = Mock()
        mock_converter.convert_to_json.return_value = '{"test": true}'
        mock_converter_class.return_value = mock_converter

        result = convert_legal_document("test.pdf", output_format="json")

        assert result == '{"test": true}'
        mock_converter.convert_to_json.assert_called_once()

    def test_invalid_format(self):
        """Testa formato inválido."""
        with pytest.raises(ValueError, match="Formato não suportado"):
            convert_legal_document("test.pdf", output_format="invalid")


class TestAudioBackend:
    """Testes para o backend de áudio."""

    def test_audio_backend_import(self):
        """Testa se o backend de áudio pode ser importado."""
        from docling.backend.audio_backend import AudioDocumentBackend

        assert AudioDocumentBackend is not None

    def test_audio_supported_formats(self):
        """Testa formatos suportados pelo backend de áudio."""
        from docling.backend.audio_backend import AudioDocumentBackend
        from docling.datamodel.base_models import InputFormat

        formats = AudioDocumentBackend.supported_formats()
        assert InputFormat.AUDIO in formats


class TestVideoBackend:
    """Testes para o backend de vídeo."""

    def test_video_backend_import(self):
        """Testa se o backend de vídeo pode ser importado."""
        from docling.backend.video_backend import VideoDocumentBackend

        assert VideoDocumentBackend is not None

    def test_video_supported_formats(self):
        """Testa formatos suportados pelo backend de vídeo."""
        from docling.backend.video_backend import VideoDocumentBackend
        from docling.datamodel.base_models import InputFormat

        formats = VideoDocumentBackend.supported_formats()
        assert InputFormat.VIDEO in formats


class TestLegalPipeline:
    """Testes para o pipeline jurídico."""

    def test_legal_pipeline_import(self):
        """Testa se o pipeline jurídico pode ser importado."""
        from docling.pipeline.legal_pipeline import LegalPipeline

        assert LegalPipeline is not None

    def test_legal_pipeline_options(self):
        """Testa opções do pipeline jurídico."""
        from docling.pipeline.legal_pipeline import LegalPipelineOptions

        options = LegalPipelineOptions()
        assert options.extract_hierarchy is True


class TestInputFormats:
    """Testes para os novos formatos de entrada."""

    def test_audio_format_exists(self):
        """Testa se formato AUDIO foi adicionado."""
        from docling.datamodel.base_models import InputFormat

        assert hasattr(InputFormat, 'AUDIO')
        assert InputFormat.AUDIO == "audio"

    def test_video_format_exists(self):
        """Testa se formato VIDEO foi adicionado."""
        from docling.datamodel.base_models import InputFormat

        assert hasattr(InputFormat, 'VIDEO')
        assert InputFormat.VIDEO == "video"

    def test_audio_extensions(self):
        """Testa extensões de arquivo de áudio."""
        from docling.datamodel.base_models import FormatToExtensions, InputFormat

        audio_exts = FormatToExtensions.get(InputFormat.AUDIO, [])
        assert "mp3" in audio_exts
        assert "wav" in audio_exts
        assert "m4a" in audio_exts

    def test_video_extensions(self):
        """Testa extensões de arquivo de vídeo."""
        from docling.datamodel.base_models import FormatToExtensions, InputFormat

        video_exts = FormatToExtensions.get(InputFormat.VIDEO, [])
        assert "mp4" in video_exts
        assert "avi" in video_exts
        assert "mkv" in video_exts

    def test_audio_mimetypes(self):
        """Testa mimetypes de áudio."""
        from docling.datamodel.base_models import FormatToMimeType, InputFormat

        audio_mimes = FormatToMimeType.get(InputFormat.AUDIO, [])
        assert "audio/mpeg" in audio_mimes
        assert "audio/wav" in audio_mimes

    def test_video_mimetypes(self):
        """Testa mimetypes de vídeo."""
        from docling.datamodel.base_models import FormatToMimeType, InputFormat

        video_mimes = FormatToMimeType.get(InputFormat.VIDEO, [])
        assert "video/mp4" in video_mimes
        assert "video/x-msvideo" in video_mimes


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
