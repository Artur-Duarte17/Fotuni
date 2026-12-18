# Módulos e API do Fotuni

4 de novembro de 2026 · Rascunho alinhado à [arquitetura candidata](arquitetura.md) e ao [contrato OpenAPI](fotuni_v1.openapi.yaml).

## Fronteiras

A API Java organiza identidade, eventos, mídia, buscas, coleções e exportação. O PostgreSQL mantém metadados e progresso. O worker Java gera prévias e ZIPs. A análise de imagens usa processamento separado com acesso restrito às fotos da tarefa. A solução e o índice vetorial dependem de benchmark.

## API inicial

Base proposta `/v1`. Cada rota autenticada verifica se o evento pertence à conta e se o recurso indicado pertence ao evento.

| Módulo | Rotas propostas | Responsabilidade |
|---|---|---|
| Identidade e eventos | `GET /me`, `GET /events`, `POST /events`, `GET /events/{eventId}` | Identificar sessão e listar, criar e consultar galerias próprias. |
| Seções e fotos | `GET/POST /events/{eventId}/sections`, `GET /events/{eventId}/photos`, `PATCH /events/{eventId}/photos/{photoId}` | Organizar, listar com cursor e persistir seção e seleção com controle de versão. |
| Upload | `POST /events/{eventId}/uploads`, `GET /events/{eventId}/uploads/{uploadId}`, `POST /events/{eventId}/uploads/{uploadId}/complete` | Reservar, consultar e confirmar cada arquivo. O app acompanha o lote e recupera pendências. |
| Prévia e download individual | `POST /events/{eventId}/photos/{photoId}/access` | Conceder acesso temporário à variante solicitada para a conta titular. |
| Busca facial | `POST /events/{eventId}/face-references`, `GET /events/{eventId}/face-references/{referenceId}`, `POST /events/{eventId}/face-searches`, `GET /events/{eventId}/face-searches/{searchId}` | Preparar referência a partir da galeria ou de arquivo externo, selecionar rosto e consultar sugestões por sensibilidade. |
| Coleções | `GET/POST /events/{eventId}/person-groups`, `PATCH /events/{eventId}/person-groups/{groupId}`, `GET /events/{eventId}/person-groups/{groupId}/photos`, `PUT/DELETE /events/{eventId}/person-groups/{groupId}/photos/{photoId}` | Confirmar as sugestões escolhidas, ajustar o estado dinâmico e corrigir vínculos após a criação. |
| Fotos parecidas | `GET /events/{eventId}/photos/{photoId}/similar` | Listar candidatas por imagem inteira para comparação dentro da galeria. |
| Exportação | `POST /events/{eventId}/exports`, `GET /events/{eventId}/exports/{exportId}`, `POST /events/{eventId}/exports/{exportId}/access` | Congelar e processar o ZIP da seleção ou do evento e autorizar a retirada. |

O cliente informa explicitamente os IDs no ZIP da seleção. A API congela os originais e nomes de saída no momento da solicitação, responde com o identificador do trabalho e revalida o acesso na retirada. A API rejeita seleções vazias, arquivos indisponíveis e recursos fora do evento. O pedido de exportação do evento considera todas as fotos prontas.

## Contrato interno de busca e atualização

Cada trabalho de IA carrega evento, mídia ou referência autorizada e versão do modelo. O backend Java controla as sugestões, o subconjunto aprovado e o estado da coleção. Uma mudança de sensibilidade gera uma nova consulta, e a confirmação usa apenas o subconjunto da consulta concluída escolhida.

A atualização dinâmica usa a referência e a sensibilidade aprovadas. Cada coleção guarda progresso por envio. Ao religar, recupera pendências, inclusive do período de pausa. O resultado só é incorporado se a opção estiver ativa e a foto estiver disponível, sem remoção manual registrada. A escrita do vínculo e do progresso deve tolerar repetição e falha parcial. Um trabalho antigo não pode adicionar fotos após a desativação. A política da primeira ativação e a retenção da referência externa precisam ser confirmadas na revisão técnica.

TopoFR e LVFace são candidatos para gerar representações faciais. Avaliar o checkpoint em acervo autorizado, com calibração e avaliação por evento. Comparar cobertura, falsos positivos, tempo e memória. Fixar o modelo ao medir o índice. Milvus é candidato. Se usado, filtrar por evento e versão do modelo e verificar reindexação e exclusão. [TopoFR](https://arxiv.org/abs/2410.10587) · [LVFace](https://github.com/bytedance/LVFace#license) · [Milvus](https://milvus.io/docs/filtered-search.md)
