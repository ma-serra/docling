"""Backend para processamento de arquivos de áudio com transcrição via Whisper."""
import logging
import warnings
from io import BytesIO
from pathlib import Path
from typing import Optional, Set, Union

try:
    import whisper
    WHISPER_AVAILABLE = True
except ImportError:
    WHISPER_AVAILABLE = False
    warnings.warn(
        "Whisper não está instalado. Instale com: pip install openai-whisper"
    )

from docling_core.types.doc import (
    DocItemLabel,
    DoclingDocument,
    DocumentOrigin,
    TextItem,
)

from docling.backend.abstract_backend import DeclarativeDocumentBackend
from docling.datamodel.base_models import InputFormat
from docling.datamodel.document import InputDocument

_log = logging.getLogger(__name__)


class AudioDocumentBackend(DeclarativeDocumentBackend):
    """Backend para processar arquivos de áudio e transcrevê-los em texto."""

    def __init__(self, in_doc: "InputDocument", path_or_stream: Union[BytesIO, Path]):
        super().__init__(in_doc, path_or_stream)

        self.path_or_stream = path_or_stream
        self.valid = True
        self.transcription = ""
        self.model_name = "base"  # Modelo Whisper padrão (base, small, medium, large)

        if not WHISPER_AVAILABLE:
            self.valid = False
            _log.error("Whisper não está disponível. Instale com: pip install openai-whisper")
            return

        try:
            # Se for um stream, salva temporariamente para processar
            if isinstance(self.path_or_stream, BytesIO):
                import tempfile
                with tempfile.NamedTemporaryFile(delete=False, suffix=".audio") as tmp:
                    tmp.write(self.path_or_stream.getvalue())
                    self.temp_path = Path(tmp.name)
                self.audio_path = self.temp_path
            else:
                self.audio_path = self.path_or_stream
                self.temp_path = None

            self.valid = True
            _log.debug(f"Audio backend inicializado para: {self.audio_path}")

        except Exception as e:
            self.valid = False
            _log.error(f"Erro ao inicializar backend de áudio: {e}")
            raise RuntimeError(
                f"Não foi possível inicializar backend de áudio para arquivo com hash {self.document_hash}."
            ) from e

    def _transcribe_audio(self) -> str:
        """Transcreve o áudio usando Whisper."""
        try:
            _log.info(f"Carregando modelo Whisper '{self.model_name}'...")
            model = whisper.load_model(self.model_name)

            _log.info(f"Transcrevendo áudio: {self.audio_path}")
            result = model.transcribe(str(self.audio_path))

            transcription = result["text"]
            _log.info(f"Transcrição concluída: {len(transcription)} caracteres")

            return transcription.strip()

        except Exception as e:
            _log.error(f"Erro ao transcrever áudio: {e}")
            raise RuntimeError(f"Falha na transcrição do áudio: {e}") from e

    def is_valid(self) -> bool:
        return self.valid

    def unload(self):
        """Limpa recursos e remove arquivos temporários."""
        if isinstance(self.path_or_stream, BytesIO):
            self.path_or_stream.close()

        # Remove arquivo temporário se foi criado
        if hasattr(self, 'temp_path') and self.temp_path and self.temp_path.exists():
            try:
                self.temp_path.unlink()
            except Exception as e:
                _log.warning(f"Não foi possível remover arquivo temporário {self.temp_path}: {e}")

        self.path_or_stream = None

    @classmethod
    def supports_pagination(cls) -> bool:
        return False

    @classmethod
    def supported_formats(cls) -> Set[InputFormat]:
        return {InputFormat.AUDIO}

    def convert(self) -> DoclingDocument:
        """Converte o áudio transcrito em DoclingDocument."""
        _log.debug("Convertendo áudio para documento...")

        origin = DocumentOrigin(
            filename=self.file.name or "audio_file",
            mimetype="audio/*",
            binary_hash=self.document_hash,
        )

        doc = DoclingDocument(name=self.file.stem or "audio_file", origin=origin)

        if self.is_valid():
            # Transcreve o áudio
            self.transcription = self._transcribe_audio()

            # Adiciona título indicando que é transcrição
            doc.add_text(
                label=DocItemLabel.TITLE,
                text=f"Transcrição: {self.file.name or 'Audio'}"
            )

            # Divide a transcrição em parágrafos (por quebras de linha ou pontuação)
            paragraphs = self._split_into_paragraphs(self.transcription)

            for para in paragraphs:
                if para.strip():
                    doc.add_text(
                        label=DocItemLabel.PARAGRAPH,
                        text=para.strip()
                    )
        else:
            raise RuntimeError(
                f"Não é possível converter áudio com hash {self.document_hash} "
                "porque o backend falhou ao inicializar."
            )

        return doc

    def _split_into_paragraphs(self, text: str) -> list[str]:
        """Divide o texto em parágrafos para melhor estruturação."""
        # Divide por pontos seguidos de espaço e maiúscula, ou por quebras de linha duplas
        import re

        # Primeiro tenta dividir por quebras de linha duplas
        paragraphs = text.split('\n\n')

        # Se não houver quebras duplas, divide por sentenças longas
        if len(paragraphs) == 1:
            # Divide aproximadamente a cada 500 caracteres em um ponto final
            paragraphs = []
            current = ""
            sentences = re.split(r'([.!?]\s+)', text)

            for i in range(0, len(sentences), 2):
                sentence = sentences[i]
                separator = sentences[i+1] if i+1 < len(sentences) else ""

                if len(current) + len(sentence) > 500 and current:
                    paragraphs.append(current.strip())
                    current = sentence + separator
                else:
                    current += sentence + separator

            if current:
                paragraphs.append(current.strip())

        return [p for p in paragraphs if p.strip()]
