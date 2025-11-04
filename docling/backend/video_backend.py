"""Backend para processamento de arquivos de vídeo com extração e transcrição de áudio."""
import logging
import subprocess
import warnings
from io import BytesIO
from pathlib import Path
from typing import Set, Union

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
)

from docling.backend.abstract_backend import DeclarativeDocumentBackend
from docling.datamodel.base_models import InputFormat
from docling.datamodel.document import InputDocument

_log = logging.getLogger(__name__)


class VideoDocumentBackend(DeclarativeDocumentBackend):
    """Backend para processar vídeos, extrair áudio e transcrevê-lo."""

    def __init__(self, in_doc: "InputDocument", path_or_stream: Union[BytesIO, Path]):
        super().__init__(in_doc, path_or_stream)

        self.path_or_stream = path_or_stream
        self.valid = True
        self.transcription = ""
        self.model_name = "base"  # Modelo Whisper padrão
        self.extracted_audio_path = None

        if not WHISPER_AVAILABLE:
            self.valid = False
            _log.error("Whisper não está disponível. Instale com: pip install openai-whisper")
            return

        # Verifica se ffmpeg está disponível
        if not self._check_ffmpeg():
            self.valid = False
            _log.error("FFmpeg não está disponível. Instale ffmpeg para processar vídeos.")
            return

        try:
            import tempfile

            # Se for stream, salva temporariamente
            if isinstance(self.path_or_stream, BytesIO):
                with tempfile.NamedTemporaryFile(delete=False, suffix=".video") as tmp:
                    tmp.write(self.path_or_stream.getvalue())
                    self.temp_video_path = Path(tmp.name)
                self.video_path = self.temp_video_path
            else:
                self.video_path = self.path_or_stream
                self.temp_video_path = None

            # Cria arquivo temporário para o áudio extraído
            self.temp_audio_fd, temp_audio_name = tempfile.mkstemp(suffix=".wav")
            self.extracted_audio_path = Path(temp_audio_name)

            self.valid = True
            _log.debug(f"Video backend inicializado para: {self.video_path}")

        except Exception as e:
            self.valid = False
            _log.error(f"Erro ao inicializar backend de vídeo: {e}")
            raise RuntimeError(
                f"Não foi possível inicializar backend de vídeo para arquivo com hash {self.document_hash}."
            ) from e

    def _check_ffmpeg(self) -> bool:
        """Verifica se o FFmpeg está instalado."""
        try:
            result = subprocess.run(
                ["ffmpeg", "-version"],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                timeout=5
            )
            return result.returncode == 0
        except (subprocess.SubprocessError, FileNotFoundError):
            return False

    def _extract_audio(self) -> Path:
        """Extrai o áudio do vídeo usando FFmpeg."""
        try:
            _log.info(f"Extraindo áudio de: {self.video_path}")

            # Comando FFmpeg para extrair áudio
            cmd = [
                "ffmpeg",
                "-i", str(self.video_path),
                "-vn",  # Sem vídeo
                "-acodec", "pcm_s16le",  # Codec de áudio WAV
                "-ar", "16000",  # Taxa de amostragem 16kHz (otimizado para Whisper)
                "-ac", "1",  # Mono
                "-y",  # Sobrescrever arquivo de saída
                str(self.extracted_audio_path)
            ]

            result = subprocess.run(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                timeout=300  # 5 minutos de timeout
            )

            if result.returncode != 0:
                error_msg = result.stderr.decode("utf-8", errors="ignore")
                raise RuntimeError(f"FFmpeg falhou: {error_msg}")

            _log.info(f"Áudio extraído com sucesso: {self.extracted_audio_path}")
            return self.extracted_audio_path

        except subprocess.TimeoutExpired:
            raise RuntimeError("Timeout ao extrair áudio do vídeo (>5min)")
        except Exception as e:
            _log.error(f"Erro ao extrair áudio: {e}")
            raise RuntimeError(f"Falha ao extrair áudio: {e}") from e

    def _transcribe_audio(self) -> str:
        """Transcreve o áudio extraído usando Whisper."""
        try:
            _log.info(f"Carregando modelo Whisper '{self.model_name}'...")
            model = whisper.load_model(self.model_name)

            _log.info(f"Transcrevendo áudio extraído: {self.extracted_audio_path}")
            result = model.transcribe(str(self.extracted_audio_path))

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

        # Remove arquivos temporários
        if self.temp_video_path and self.temp_video_path.exists():
            try:
                self.temp_video_path.unlink()
            except Exception as e:
                _log.warning(f"Erro ao remover vídeo temporário: {e}")

        if self.extracted_audio_path and self.extracted_audio_path.exists():
            try:
                import os
                os.close(self.temp_audio_fd)
                self.extracted_audio_path.unlink()
            except Exception as e:
                _log.warning(f"Erro ao remover áudio temporário: {e}")

        self.path_or_stream = None

    @classmethod
    def supports_pagination(cls) -> bool:
        return False

    @classmethod
    def supported_formats(cls) -> Set[InputFormat]:
        return {InputFormat.VIDEO}

    def convert(self) -> DoclingDocument:
        """Converte o vídeo (via transcrição do áudio) em DoclingDocument."""
        _log.debug("Convertendo vídeo para documento...")

        origin = DocumentOrigin(
            filename=self.file.name or "video_file",
            mimetype="video/*",
            binary_hash=self.document_hash,
        )

        doc = DoclingDocument(name=self.file.stem or "video_file", origin=origin)

        if self.is_valid():
            # Extrai áudio do vídeo
            self._extract_audio()

            # Transcreve o áudio
            self.transcription = self._transcribe_audio()

            # Adiciona título indicando que é transcrição de vídeo
            doc.add_text(
                label=DocItemLabel.TITLE,
                text=f"Transcrição de Vídeo: {self.file.name or 'Video'}"
            )

            # Divide a transcrição em parágrafos
            paragraphs = self._split_into_paragraphs(self.transcription)

            for para in paragraphs:
                if para.strip():
                    doc.add_text(
                        label=DocItemLabel.PARAGRAPH,
                        text=para.strip()
                    )
        else:
            raise RuntimeError(
                f"Não é possível converter vídeo com hash {self.document_hash} "
                "porque o backend falhou ao inicializar."
            )

        return doc

    def _split_into_paragraphs(self, text: str) -> list[str]:
        """Divide o texto em parágrafos para melhor estruturação."""
        import re

        # Primeiro tenta dividir por quebras de linha duplas
        paragraphs = text.split('\n\n')

        # Se não houver quebras duplas, divide por sentenças longas
        if len(paragraphs) == 1:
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
