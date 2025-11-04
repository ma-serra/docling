# Conversor para RAG Jurídico

Conversor unificado para processar documentos jurídicos e prepará-los para sistemas RAG (Retrieval-Augmented Generation), com suporte a múltiplos formatos e extração inteligente de hierarquia legal.

## 🎯 Características

### Formatos Suportados

#### Documentos
- **PDF**: Leis, decretos, sentenças, contratos
- **DOCX/DOC**: Documentos Word
- **MD**: Markdown
- **HTML**: Páginas web
- **CSV**: Planilhas
- **XLSX**: Excel
- **JSON**: Documentos estruturados
- **XML**: JATS, USPTO

#### Mídia (com transcrição)
- **Áudio**: MP3, WAV, M4A, FLAC, OGG, AAC, WMA
- **Vídeo**: MP4, AVI, MKV, MOV, WMV, FLV, WebM

### Extração Jurídica

O conversor identifica e estrutura automaticamente:

- **Normativos**: Leis, Decretos, Portarias, Resoluções, Medidas Provisórias
- **Estrutura Interna**: Títulos, Capítulos, Seções
- **Artigos e Subdivisões**: Artigos, Parágrafos, Incisos, Alíneas, Itens
- **Contratos**: Cláusulas e Subcláusulas

Usa **regex otimizado** para máxima precisão na identificação de elementos jurídicos.

## 📦 Instalação

### Dependências Básicas

```bash
pip install docling
```

### Para Transcrição de Áudio/Vídeo

```bash
# Instalar Whisper
pip install openai-whisper

# Instalar FFmpeg (necessário para vídeo)
# Ubuntu/Debian:
sudo apt-get install ffmpeg

# macOS:
brew install ffmpeg

# Windows:
# Baixe de https://ffmpeg.org/download.html
```

## 🚀 Uso Rápido

### Conversão Básica

```python
from docling.legal_rag_converter import LegalRAGConverter

# Cria conversor
converter = LegalRAGConverter()

# Converte documento
result = converter.convert("lei_8112.pdf")

# Exporta para Markdown
markdown = result.document.export_to_markdown()
print(markdown)
```

### Função Helper (Mais Simples)

```python
from docling.legal_rag_converter import convert_legal_document

# Conversão direta para Markdown
markdown = convert_legal_document("lei.pdf", output_format="markdown")

# Conversão para JSON
json_data = convert_legal_document("contrato.pdf", output_format="json")

# Conversão para HTML
html = convert_legal_document("sentenca.pdf", output_format="html")
```

## 📖 Exemplos Detalhados

### 1. Extração de Artigos

```python
from docling.legal_rag_converter import LegalRAGConverter

converter = LegalRAGConverter()

# Extrai apenas artigos de uma lei
articles = converter.extract_articles("lei_completa.pdf")

for num, text in articles:
    print(f"Art. {num}: {text}")
```

### 2. Extração de Cláusulas Contratuais

```python
converter = LegalRAGConverter()

# Extrai cláusulas de contrato
clauses = converter.extract_clauses("contrato.pdf")

for num, text in clauses:
    print(f"Cláusula {num}: {text}")
```

### 3. Transcrição de Áudio

```python
# Transcreve áudio de audiência
converter = LegalRAGConverter(
    enable_audio=True,
    whisper_model="base"  # ou "small", "medium", "large"
)

result = converter.convert("audiencia_gravacao.mp3")
transcription = result.document.export_to_text()

# Salva transcrição
with open("transcricao.txt", "w", encoding="utf-8") as f:
    f.write(transcription)
```

### 4. Transcrição de Vídeo

```python
# Extrai áudio e transcreve vídeo
converter = LegalRAGConverter(
    enable_video=True,
    whisper_model="base"
)

result = converter.convert("depoimento.mp4")
transcription = result.document.export_to_text()
```

### 5. Conversão em Lote

```python
converter = LegalRAGConverter()

documentos = [
    "lei_8112.pdf",
    "lei_9784.pdf",
    "contrato.docx",
    "audiencia.mp3",
    "depoimento.mp4"
]

for result in converter.convert_all(documentos):
    print(f"Processado: {result.input.file.name}")
    if result.document:
        # Salva resultado
        markdown = result.document.export_to_markdown()
        with open(f"{result.input.file.stem}.md", "w") as f:
            f.write(markdown)
```

### 6. Preparação para RAG

```python
import json

converter = LegalRAGConverter(enable_legal_extraction=True)
result = converter.convert("lei_completa.pdf")

# Exporta para JSON estruturado
doc_json = result.document.export_to_json()
doc_data = json.loads(doc_json)

# Cria chunks para embeddings
chunks = []
for item in doc_data.get("texts", []):
    text = item.get("text", "")
    if len(text) > 50:
        chunks.append({
            "text": text,
            "type": item.get("label", "unknown"),
            "metadata": {
                "source": result.input.file.name,
                "page": item.get("prov", [{}])[0].get("page", 0)
            }
        })

# Salva chunks para sistema RAG
with open("rag_chunks.json", "w", encoding="utf-8") as f:
    json.dump(chunks, f, ensure_ascii=False, indent=2)
```

### 7. Configuração Customizada

```python
from docling.datamodel.base_models import InputFormat

converter = LegalRAGConverter(
    enable_legal_extraction=True,  # Extração jurídica
    enable_audio=True,              # Habilita áudio
    enable_video=False,             # Desabilita vídeo
    whisper_model="medium",         # Modelo Whisper
    allowed_formats=[               # Formatos permitidos
        InputFormat.PDF,
        InputFormat.DOCX,
        InputFormat.AUDIO,
    ]
)
```

### 8. Tratamento de Erros

```python
converter = LegalRAGConverter()

try:
    result = converter.convert("documento.pdf", raises_on_error=False)

    if result.status.value == "success":
        print("✓ Conversão bem-sucedida")
        markdown = result.document.export_to_markdown()
    else:
        print(f"✗ Falha: {result.status.value}")
        for error in result.errors:
            print(f"  - {error.error_message}")

except Exception as e:
    print(f"Erro crítico: {e}")
```

## 🔧 Configuração Avançada

### Modelos Whisper

Escolha o modelo baseado no trade-off velocidade/qualidade:

- **tiny**: Mais rápido, menor qualidade
- **base**: Balanceado (padrão)
- **small**: Boa qualidade
- **medium**: Alta qualidade
- **large**: Máxima qualidade, mais lento

```python
converter = LegalRAGConverter(whisper_model="medium")
```

### Desabilitar Extração Jurídica

Para processar documentos não-jurídicos:

```python
converter = LegalRAGConverter(enable_legal_extraction=False)
```

### Formatos Específicos

```python
from docling.datamodel.base_models import InputFormat

# Apenas PDFs e áudio
converter = LegalRAGConverter(
    allowed_formats=[InputFormat.PDF, InputFormat.AUDIO]
)
```

## 📊 Formatos de Saída

### Markdown

```python
markdown = result.document.export_to_markdown()
```

Ideal para:
- Leitura humana
- Documentação
- Preview

### JSON

```python
json_str = result.document.export_to_json()
```

Ideal para:
- Sistemas RAG
- APIs
- Armazenamento estruturado

### HTML

```python
html = result.document.export_to_html()
```

Ideal para:
- Visualização web
- Relatórios
- Publicação

### Texto Puro

```python
text = result.document.export_to_text()
```

Ideal para:
- Análise de texto
- Busca simples
- Embeddings

## 🎓 Arquitetura

### Componentes Principais

1. **AudioDocumentBackend**: Processa áudio com Whisper
2. **VideoDocumentBackend**: Extrai áudio de vídeo e transcreve
3. **LegalHierarchyExtractor**: Extrai estrutura jurídica com regex
4. **LegalPipeline**: Pipeline especializado para documentos jurídicos
5. **LegalRAGConverter**: Interface unificada de alto nível

### Fluxo de Processamento

```
Documento → Backend → Pipeline → DoclingDocument → Export
                          ↓
                   Legal Extractor
                   (se habilitado)
```

## 🐛 Troubleshooting

### Whisper não encontrado

```bash
pip install openai-whisper
```

### FFmpeg não encontrado

Instale o FFmpeg conforme seu sistema operacional (veja seção Instalação).

### Erro ao processar vídeo grande

Use um modelo Whisper menor ou aumente o timeout:

```python
# No código do backend, edite o timeout se necessário
# Por padrão é 300 segundos (5 minutos)
```

### Hierarquia jurídica não extraída

Certifique-se de que:
1. `enable_legal_extraction=True`
2. O documento contém estrutura jurídica reconhecível
3. O formato do documento é suportado (PDF, DOCX, MD, HTML)

## 📝 Exemplos Práticos

Execute os exemplos interativos:

```bash
python examples/legal_rag_examples.py
```

Exemplos incluem:
1. Conversão básica de PDF
2. Extração de artigos
3. Extração de cláusulas
4. Transcrição de áudio
5. Transcrição de vídeo
6. Conversão em lote
7. Configuração customizada
8. Preparação para RAG
9. Conversão rápida
10. Tratamento de erros

## 🤝 Contribuindo

Este conversor foi construído sobre o Docling. Para contribuir:

1. Adicione novos padrões regex em `utils/legal_extractor.py`
2. Crie novos backends para formatos adicionais
3. Melhore os pipelines existentes
4. Adicione testes e exemplos

## 📄 Licença

MIT License - Mesmo que o Docling

## 🔗 Links Úteis

- [Docling](https://github.com/docling-project/docling)
- [Whisper](https://github.com/openai/whisper)
- [FFmpeg](https://ffmpeg.org/)

---

**Desenvolvido para facilitar o processamento de documentos jurídicos em sistemas RAG** 🎯⚖️
