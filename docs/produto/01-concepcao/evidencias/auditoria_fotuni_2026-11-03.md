# Auditoria do Fotuni e da Biblioteca de Software

03/11/2026 · Base Git `principia-rework`, commit `d9e8503`.

## Resultado e escopo

A aplicação local oferece uma base de recuperação de imagens verificável. Uma galeria compartilhada precisa de uma nova fronteira de acesso, armazenamento e operação. A Biblioteca fornece fundamentos para essas decisões. Seus materiais continuam sujeitos à conferência de origem e versão. O plano da época converteu os achados em entregas da proposta anterior.

A auditoria percorreu o catálogo inteiro e a estrutura do acervo, amostrou os materiais relevantes, leu os fluxos e adaptadores de maior impacto, executou a suíte existente e comparou o hash do pacote institucional. A revisão integral de conteúdo de cada página, o teste com fotos reais, o benchmark de IA e um teste de penetração de implantação estão fora da evidência desta rodada.

## 1 Biblioteca

| Verificação | Resultado |
|---|---|
| Catálogo e auditoria estrutural | 200 IDs únicos em cada inventário, com correspondência integral. |
| Arquivos | 200 originais e 200 conversões Markdown. Todos os caminhos catalogados resolvem e são únicos. |
| Formatos | 176 PDFs, 16 DOCX, 4 PPTX, 3 TXT e 1 XLSX. |
| Unidades | 9.130 unidades no inventário, incluindo 7.996 páginas PDF. Zero unidades marcadas como ausentes. |
| Links | 6.170 destinos locais verificados no índice, temas, fichas e conversões. Zero arquivos-alvo ausentes na extração de links Markdown. Âncoras e conteúdo dos destinos exigem outra verificação. |
| Revisão | 200 registros com revisão pendente. 105 com pendências declaradas. 79 documentos com OCR, totalizando 1.423 páginas. A auditoria automática do catálogo registra zero divergências de extração. |
| Duplicação | Dois grupos de originais com conteúdo binário idêntico, uma cópia adicional em cada grupo. Preservar até confirmar a razão para cada entrada. |
| Navegação | 13 disciplinas e duas fichas práticas. Há espaço para fichas específicas do produto sem duplicar os materiais. |

O índice é adequado para localizar conteúdos. A presença de um cabeçalho de página não garante que a leitura esteja correta. Há trechos de extração fora de ordem em *Processo e Ciclo de Vida*, p. 18, por exemplo. Em cada decisão que dependa de uma figura, trecho de código, fórmula ou resultado de OCR, confirmar a página no original. Priorizar as páginas usadas pelo Fotuni antes de qualquer recatalogação.

### Aplicação por disciplina

Os IDs abaixo correspondem ao [catálogo](<C:/OneDriePessoal/OneDrive/Documentos/Biblioteca de Software/catalogo.json>). Os trechos lidos serviram como referência conceitual. Para as demais disciplinas, a tabela registra onde procurar quando surgir a decisão.

| Disciplina | Uso no Fotuni |
|---|---|
| Banco de Dados II | Ficha de modelagem, fonte 001 p. 11–13. Modelo conceitual antes do lógico. ID 003 p. 14–15. Concorrência, atualização perdida e bloqueio, aplicados à revisão e liberação. |
| Estrutura de Dados II | Ficha de busca por chave. Apoio à escolha de índices para evento e ordem. Busca vetorial exige benchmark próprio. |
| Redes | Base para separar latência de API, tempo de envio e transferência de imagem em rede móvel. |
| Análise e Projeto Orientado a Objetos | Relacionar atores, regras, entidades, casos de uso e fronteiras entre mídia e autorização. |
| Elaboração de Projeto | Organizar problema, hipótese, método, evidência, cronograma e revisão das metas. |
| Mineração de Dados | Apoiar a separação entre ajuste e avaliação. Usar a monografia e fontes primárias para protocolo de recuperação multimodal. |
| Programação para Web II | ID 069 p. 1 para testes funcionais e estruturais. ID 078 p. 2–3 para envio HTTP. Consultar ID 065 na revisão do contrato REST. |
| IHC | ID 082 seções 1–3 para tarefas e pensar em voz alta. Revisão heurística por fluxo e acompanhamento de erro e recuperação. |
| Segurança | ID 136 p. 4 para identidade. Complementar com documentação atual sobre autorização por objeto, sessão e upload. |
| Sistemas Distribuídos | ID 156 p. 7–10 para desacoplamento e filas. Aplicação ao worker, sem assumir entrega exatamente uma vez. |
| Construção de Sistema | Estruturar incrementos, artefatos de aceitação e retrospectiva após teste. |
| Flutter | Referência de evolução se houver razão para aplicativo nativo. |
| Ética | Finalidade, minimização e avaliação de impacto sobre pessoas fotografadas. Usar fontes oficiais para a interpretação jurídica. |

**Lacunas da biblioteca para este produto.** Upload direto a objeto, URLs assinadas e revogação, autorização multiusuário, recuperação de backup com remoções, custos de nuvem, licenciamento de pesos, critérios de acessibilidade, busca multimodal e tratamento de biometria precisam de fontes primárias complementares. Manter uma ficha por decisão com trecho, versão, evidência e implicação. [Índice do acervo](<C:/OneDriePessoal/OneDrive/Documentos/Biblioteca de Software/indice.md>) · [OWASP Upload](https://cheatsheetseries.owasp.org/cheatsheets/File_Upload_Cheat_Sheet.html) · [WCAG 2.2](https://www.w3.org/TR/WCAG22/)

## 2 Software e evidências

- **101 testes passaram** com `python -m unittest discover -s tests -q` no ambiente local Python do projeto. A suíte cobre arquitetura, métodos de ranking, proveniência, imagens HEIC e JPEG grande, prévias, preparação, trabalhos, resumo, sessão e interação Streamlit. O ambiente emitiu avisos Streamlit, inclusive de migração de `use_container_width`.
- O SHA-512 recalculado do pacote IHC v4 coincide com o arquivo de referência. O pacote congelado e o checkout têm papéis distintos. O checklist institucional registra demonstração e revisão técnica, com formulário e protocolo pendentes. [Checklist de registro](C:/Projeto_de_Pesquisa_arquivo_local/05_Registro_de_Software/CHECKLIST.md)
- O teste de aceitação com modelos reais existe e opera via AppTest com upload programático. A evidência anterior é funcional. Nesta auditoria, nenhuma foto real foi reprocessada ou aberta, e o upload de um navegador, a carga do produto e a taxa de acerto de busca continuam a medir. [Script de aceitação](C:/Projeto_de_Pesquisa/scripts/validate_app_acceptance.py:1)
- A referência interna a `docs/plano_produto_fotuni.md` estava sem destino no checkout durante a auditoria. A especificação desta rodada integra o histórico. [Especificação](../../historico/Fotuni_Especificacao_Completa.docx)

### Achados técnicos

| ID | Prioridade para produto | Evidência e encaminhamento |
|---|---|---|
| A01 | Bloqueia exposição | UI aceita pasta local e caminhos de índices no perfil Pesquisa. A sessão Streamlit organiza a navegação. Criar API com autenticação, autorização por objeto e armazenamento privado antes de qualquer compartilhamento. [Entrada da interface](C:/Projeto_de_Pesquisa/scripts/app/streamlit_app.py:29) |
| A02 | Bloqueia upload remoto | A referência é lida para memória e gravada em `outputs/app_uploads` por hash. Usar pipeline próprio com reserva, streaming ou envio direto, tamanho, limite de pixels, validação no worker e expiração. [Gravação local](C:/Projeto_de_Pesquisa/scripts/app/runtime.py:79) |
| A03 | Bloqueia operação remota | Preparação usa subprocesso e estado local por álbum. Reaproveitar conceitos de progresso e diagnóstico. Implementar fila persistente, posse temporária, idempotência e exclusão reconciliada. [Trabalhos locais](C:/Projeto_de_Pesquisa/scripts/retrieval/adapters/album_jobs.py:116) |
| A04 | Limita migração da busca | Índices NumPy/CSV validam correspondência da quantidade de linhas. Resultados carregam caminhos locais. Versionar índices, validar esquema e identificar foto por ID estável. Filtrar escopo antes do ranking. [Leitura de índices](C:/Projeto_de_Pesquisa/scripts/retrieval/adapters/index_store.py:9) · [Ranking](C:/Projeto_de_Pesquisa/scripts/retrieval/application/search.py:10) |
| A05 | Bloqueia busca facial comercial | Pesos `buffalo_l` com restrição de pesquisa não comercial. Revisar licenças, titularidade institucional, papéis LGPD, exclusão e métricas antes de ativar. [Dados e modelos](C:/Projeto_de_Pesquisa/docs/dados_modelos_privacidade.md) · [InsightFace](https://github.com/deepinsight/insightface#license) |
| A06 | Bloqueia reprodução da implantação | Lock é Windows x64 Python 3.10 com CUDA. Definir dependências do produto CPU/Linux separadas, build limpo, verificação de licenças, migrações e CI. [Ambiente atual](C:/Projeto_de_Pesquisa/requirements/README.md) |
| A07 | Delimita reutilização | Domínio e casos de uso têm fronteiras cobertas por testes. Reutilizar similaridade e métricas quando a busca entrar. Preservar indexadores, pesos, manifests e formatos de evidência no contexto científico. [Arquitetura](C:/Projeto_de_Pesquisa/docs/arquitetura_software.md) |
| A08 | Exige teste de produto | O checkout não entrega convites, mídia protegida, controle de entrega, autorização por conta ou busca por texto. Cobrir jornada web com duas contas e dispositivos reais. |

### O que serve agora

Reaproveitar a experiência de navegação, paginação, ampliação, progresso e falha por etapa. Usar as funções de imagem como referência, conferindo limites e metadados no novo pipeline. A implantação inicial só precisa de geração de derivados e galeria. Módulos de modelo e pesos entram em outra etapa e por decisão explícita.
