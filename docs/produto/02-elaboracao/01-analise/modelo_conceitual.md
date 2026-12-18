# Modelo conceitual do Fotuni

Marco II · Rascunho de análise · [Requisitos e casos de uso](requisitos_e_casos_de_uso.md)

## Ator e jornada

A fotógrafa autenticada cria a própria galeria (UC01), envia fotos (UC03), revisa e seleciona (UC04), encontra pessoas ou fotos parecidas (UC07 e UC08), mantém coleções (UC05) e baixa os arquivos (UC06).

## Conceitos e relações

```mermaid
classDiagram
    Conta "1" -- "0..*" Evento : possui
    Evento "1" -- "0..*" Secao : organiza
    Evento "1" -- "0..*" Foto : reúne
    Secao "1" -- "0..*" Foto : contém
    Foto "1" -- "0..*" Variante : possui
    Evento "1" -- "0..*" Envio : recebe
    Envio "0..1" -- "0..1" Foto : origina
    Evento "1" -- "0..*" ConsultaFacial : delimita
    ReferenciaFacial "1" -- "0..*" ConsultaFacial : orienta
    ConsultaFacial "1" -- "0..*" SugestaoFacial : retorna
    Foto "1" -- "0..*" SugestaoFacial : aparece
    Evento "1" -- "0..*" ColecaoPessoa : contém
    ReferenciaFacial "1" -- "0..*" ColecaoPessoa : orienta
    ColecaoPessoa "1" -- "0..*" VinculoColecao : registra
    Foto "1" -- "0..*" VinculoColecao : integra
    Evento "1" -- "0..*" Exportacao : gera
    Exportacao "1" -- "1..*" ItemExportado : congela
    Foto "1" -- "0..*" ItemExportado : identifica
```

- A conta autenticada é titular do evento. Seção, foto, consulta, coleção e exportação pertencem ao mesmo evento. A seleção da fotógrafa acompanha as fotos da galeria.
- Uma referência facial aponta para um rosto de uma foto da galeria ou para um rosto extraído de imagem externa autorizada. A retenção da imagem externa e do descritor será definida no projeto técnico. A coleção guarda a referência e o critério usados na confirmação.
- O vínculo de coleção registra inclusão ou remoção manual. A remoção bloqueia inclusão automática daquela foto. O progresso da coleção dinâmica é registrado separadamente para retomar o trabalho após pausa ou falha.
- A exportação congela seus itens na solicitação, com a versão do arquivo e nome de saída. Alterações na seleção após a solicitação não modificam esse manifesto.
- A busca de fotos parecidas é uma consulta no evento. A persistência de grupos automáticos depende da validação da D09.
