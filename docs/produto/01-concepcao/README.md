# Marco I Concepção

**Estado: em revisão por Artur.** A [especificação completa](../Fotuni_Especificacao_Completa.docx) reúne as decisões D01 a D09, os detalhes da interface, as propostas técnicas e os trabalhos futuros.

## Problema e visão

A fotógrafa usa o Drive para subir fotos sem edição, selecionar o que vai editar e entregar as versões finais. Usa o computador para lotes grandes e prefere o tablet para revisar. O Fotuni propõe uma galeria privada, de uso individual, para armazenar e gerenciar as fotos de cada evento desde a captura.

A proposta se apoia no relato da fotógrafa, na [auditoria da aplicação local](evidencias/auditoria_fotuni_2026-11-03.md) e nas [observações de uso do Pic-Time](evidencias/pic-time_2026-11-04.md).

## Recorte do MVP

| Recorte | Capacidade |
|---|---|
| **MVP** | Galeria privada por evento, envio em lote com retomada, prévias, seções, seleção, coleções por pessoa com atualização dinâmica opcional, busca de fotos parecidas, download individual e ZIP da seleção ou do evento. |
| **Condicionado a teste** | Grupos automáticos de fotos parecidas e ajuste de sensibilidade na busca por imagem inteira. A escolha da solução facial depende de qualidade, licença e privacidade. |
| **Trabalho futuro** | RAW, vídeo, busca textual, colaboração, portfólio público, compartilhamento com clientes, prévia protegida e opções de entrega e venda. |

**Jornada.** Criar galeria → enviar → organizar e revisar → buscar e comparar → selecionar → baixar.

## Validação e planejamento

Cada participante organiza sua própria galeria, encontra fotos de uma pessoa, seleciona algumas e confere que o ZIP contém exatamente os arquivos escolhidos. Duas pessoas participam após o aceite técnico do MVP.

O aceite técnico verifica isolamento entre contas, compatibilidade dos formatos, retomada do envio e qualidade das buscas. A meta de teste é um lote de **500 fotos**, com **300** como referência. A especificação detalha as verificações e os critérios de cada risco.

O desenvolvimento é individual, com disponibilidade flexível e orçamento de **R$ 0 para serviços**. A [Elaboração](../02-elaboracao/README.md) detalha arquitetura, contratos e testes. A [Construção](../03-construcao/README.md) começa após o fechamento documental e usa práticas de Scrum acompanhadas no GitHub Projects e nas Issues.

## Encerramento

O Marco I fecha com a aprovação de Artur sobre a visão, o recorte, o critério de sucesso e os riscos. As verificações de carga, qualidade de busca, licença de IA e infraestrutura seguem nos marcos seguintes.
