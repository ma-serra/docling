"""
Exemplos de uso do LegalRAGConverter

Este arquivo demonstra como usar o conversor para RAG jurídico
com diferentes tipos de documentos.
"""

from pathlib import Path
from docling.legal_rag_converter import LegalRAGConverter, convert_legal_document


def example_1_basic_pdf_conversion():
    """Exemplo 1: Conversão básica de PDF para Markdown."""
    print("=" * 80)
    print("EXEMPLO 1: Conversão Básica de PDF")
    print("=" * 80)

    converter = LegalRAGConverter()

    # Converte um PDF de lei
    result = converter.convert("lei_8112_1990.pdf")

    # Exporta para markdown
    markdown = result.document.export_to_markdown()
    print(markdown[:500])  # Mostra primeiros 500 caracteres

    # Salva em arquivo
    with open("output_lei.md", "w", encoding="utf-8") as f:
        f.write(markdown)

    print("\n✓ Documento convertido e salvo em output_lei.md")


def example_2_extract_articles():
    """Exemplo 2: Extração de artigos de uma lei."""
    print("\n" + "=" * 80)
    print("EXEMPLO 2: Extração de Artigos")
    print("=" * 80)

    converter = LegalRAGConverter()

    # Extrai apenas os artigos
    articles = converter.extract_articles("lei_8112_1990.pdf")

    print(f"\nTotal de artigos extraídos: {len(articles)}\n")

    # Mostra os 3 primeiros artigos
    for num, text in articles[:3]:
        print(f"Art. {num}:")
        print(f"  {text[:200]}...")
        print()


def example_3_contract_clauses():
    """Exemplo 3: Extração de cláusulas de contrato."""
    print("\n" + "=" * 80)
    print("EXEMPLO 3: Extração de Cláusulas Contratuais")
    print("=" * 80)

    converter = LegalRAGConverter()

    # Extrai cláusulas de um contrato
    clauses = converter.extract_clauses("contrato_exemplo.pdf")

    print(f"\nTotal de cláusulas extraídas: {len(clauses)}\n")

    for num, text in clauses[:5]:
        print(f"Cláusula {num}:")
        print(f"  {text[:150]}...")
        print()


def example_4_audio_transcription():
    """Exemplo 4: Transcrição de áudio de audiência."""
    print("\n" + "=" * 80)
    print("EXEMPLO 4: Transcrição de Áudio")
    print("=" * 80)

    # Ativa transcrição de áudio
    converter = LegalRAGConverter(
        enable_audio=True,
        whisper_model="base"  # Usa modelo base (mais rápido)
    )

    # Transcreve áudio de uma audiência
    print("\nTranscrevendo áudio da audiência...")
    result = converter.convert("audiencia_gravacao.mp3")

    # Exporta transcrição
    transcription = result.document.export_to_text()
    print(f"\nTranscrição ({len(transcription)} caracteres):")
    print(transcription[:500])

    # Salva transcrição
    with open("output_audiencia.txt", "w", encoding="utf-8") as f:
        f.write(transcription)

    print("\n✓ Transcrição salva em output_audiencia.txt")


def example_5_video_transcription():
    """Exemplo 5: Transcrição de vídeo de depoimento."""
    print("\n" + "=" * 80)
    print("EXEMPLO 5: Transcrição de Vídeo")
    print("=" * 80)

    converter = LegalRAGConverter(
        enable_video=True,
        whisper_model="base"
    )

    print("\nExtraindo e transcrevendo áudio do vídeo...")
    result = converter.convert("depoimento_testemunha.mp4")

    transcription = result.document.export_to_text()
    print(f"\nTranscrição do vídeo ({len(transcription)} caracteres):")
    print(transcription[:500])

    with open("output_depoimento.txt", "w", encoding="utf-8") as f:
        f.write(transcription)

    print("\n✓ Transcrição salva em output_depoimento.txt")


def example_6_batch_conversion():
    """Exemplo 6: Conversão em lote de múltiplos documentos."""
    print("\n" + "=" * 80)
    print("EXEMPLO 6: Conversão em Lote")
    print("=" * 80)

    converter = LegalRAGConverter()

    # Lista de documentos para processar
    documents = [
        "lei_8112.pdf",
        "lei_9784.pdf",
        "decreto_1234.pdf",
        "contrato.docx",
        "parecer.md",
    ]

    print(f"\nProcessando {len(documents)} documentos...\n")

    for result in converter.convert_all(documents):
        filename = result.input.file.name
        status = result.status.value

        if result.document:
            # Salva cada documento em JSON
            json_output = result.document.export_to_json()
            output_file = f"output_{Path(filename).stem}.json"

            with open(output_file, "w", encoding="utf-8") as f:
                f.write(json_output)

            print(f"✓ {filename}: {status} -> {output_file}")
        else:
            print(f"✗ {filename}: {status}")


def example_7_custom_format_options():
    """Exemplo 7: Configuração customizada de formatos."""
    print("\n" + "=" * 80)
    print("EXEMPLO 7: Configuração Customizada")
    print("=" * 80)

    from docling.datamodel.base_models import InputFormat
    from docling.legal_rag_converter import AudioFormatOption

    # Cria conversor com configuração específica
    converter = LegalRAGConverter(
        enable_legal_extraction=True,
        enable_audio=True,
        enable_video=False,  # Desabilita vídeo
        whisper_model="small",  # Usa modelo maior para melhor qualidade
        allowed_formats=[
            InputFormat.PDF,
            InputFormat.DOCX,
            InputFormat.AUDIO,
        ]
    )

    print("\nConversor configurado com:")
    print("  - Extração jurídica: HABILITADA")
    print("  - Áudio: HABILITADO (modelo 'small')")
    print("  - Vídeo: DESABILITADO")
    print("  - Formatos: PDF, DOCX, AUDIO")


def example_8_export_to_rag_format():
    """Exemplo 8: Preparação para sistema RAG."""
    print("\n" + "=" * 80)
    print("EXEMPLO 8: Preparação para RAG")
    print("=" * 80)

    import json

    converter = LegalRAGConverter(enable_legal_extraction=True)

    result = converter.convert("lei_completa.pdf")

    # Exporta para JSON (formato estruturado para RAG)
    doc_json = result.document.export_to_json()
    doc_data = json.loads(doc_json)

    print(f"\nDocumento estruturado:")
    print(f"  - Nome: {doc_data.get('name', 'N/A')}")
    print(f"  - Elementos: {len(doc_data.get('texts', []))}")

    # Cria chunks para embeddings
    chunks = []
    for item in doc_data.get("texts", []):
        text = item.get("text", "")
        if len(text) > 50:  # Ignora textos muito curtos
            chunks.append({
                "text": text,
                "type": item.get("label", "unknown"),
                "metadata": {
                    "source": result.input.file.name,
                    "page": item.get("prov", [{}])[0].get("page", 0)
                }
            })

    print(f"  - Chunks para RAG: {len(chunks)}")

    # Salva chunks
    with open("rag_chunks.json", "w", encoding="utf-8") as f:
        json.dump(chunks, f, ensure_ascii=False, indent=2)

    print("\n✓ Chunks salvos em rag_chunks.json")


def example_9_quick_conversion():
    """Exemplo 9: Conversão rápida com função helper."""
    print("\n" + "=" * 80)
    print("EXEMPLO 9: Conversão Rápida")
    print("=" * 80)

    # Usa função helper para conversão rápida
    markdown = convert_legal_document(
        "lei_simples.pdf",
        output_format="markdown",
        enable_legal_extraction=True
    )

    print("\nDocumento convertido:")
    print(markdown[:400])


def example_10_error_handling():
    """Exemplo 10: Tratamento de erros."""
    print("\n" + "=" * 80)
    print("EXEMPLO 10: Tratamento de Erros")
    print("=" * 80)

    converter = LegalRAGConverter()

    documents = [
        "documento_valido.pdf",
        "arquivo_inexistente.pdf",
        "documento_corrompido.pdf",
    ]

    for doc_path in documents:
        try:
            result = converter.convert(doc_path, raises_on_error=False)

            if result.status.value == "success":
                print(f"✓ {doc_path}: Convertido com sucesso")
            else:
                print(f"✗ {doc_path}: Falhou - {result.status.value}")
                if result.errors:
                    for error in result.errors:
                        print(f"    Erro: {error.error_message}")

        except Exception as e:
            print(f"✗ {doc_path}: Exceção - {str(e)}")


# Função principal para rodar todos os exemplos
def run_all_examples():
    """Executa todos os exemplos."""
    examples = [
        ("Conversão Básica de PDF", example_1_basic_pdf_conversion),
        ("Extração de Artigos", example_2_extract_articles),
        ("Extração de Cláusulas", example_3_contract_clauses),
        ("Transcrição de Áudio", example_4_audio_transcription),
        ("Transcrição de Vídeo", example_5_video_transcription),
        ("Conversão em Lote", example_6_batch_conversion),
        ("Configuração Customizada", example_7_custom_format_options),
        ("Preparação para RAG", example_8_export_to_rag_format),
        ("Conversão Rápida", example_9_quick_conversion),
        ("Tratamento de Erros", example_10_error_handling),
    ]

    print("\n" + "=" * 80)
    print("EXEMPLOS DE USO - LEGAL RAG CONVERTER")
    print("=" * 80)
    print("\nEscolha um exemplo para executar:\n")

    for i, (name, _) in enumerate(examples, 1):
        print(f"{i:2d}. {name}")

    print(f"\n 0. Executar todos os exemplos")
    print("\n" + "=" * 80)

    try:
        choice = int(input("\nDigite o número do exemplo: "))

        if choice == 0:
            for name, func in examples:
                try:
                    func()
                except Exception as e:
                    print(f"\n✗ Erro no exemplo '{name}': {e}")
        elif 1 <= choice <= len(examples):
            examples[choice - 1][1]()
        else:
            print("Opção inválida!")

    except ValueError:
        print("Entrada inválida!")
    except KeyboardInterrupt:
        print("\n\nExecução cancelada pelo usuário.")


if __name__ == "__main__":
    # Executa interface interativa
    run_all_examples()
