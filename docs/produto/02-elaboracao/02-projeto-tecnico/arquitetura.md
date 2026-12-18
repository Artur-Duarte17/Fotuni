# Arquitetura proposta para o Fotuni

Proposta para validação · 04/11/2026. O MVP é uma galeria privada de uso individual. Cada conta é titular das próprias galerias. O recorte inclui coleções por pessoa, busca por foto inteira e ZIP da seleção ou do evento. A adoção da solução facial depende de licença, qualidade e privacidade.

O recorte de plataformas alinhado é Flutter para Android, Windows, Web e iOS/iPadOS, consumindo uma API Java. A prova de plataforma deve confirmar o fluxo de arquivos em cada alvo. O [estudo de caso ClassVision](<C:/OneDriePessoal/OneDrive/Documentos/Biblioteca de Software/fichas/ClassVision/README.md>) fundamenta os contratos, a matriz de aceitação e a adaptação de arquivos para Web.

Este rascunho pertence ao [Marco II Elaboração](../README.md). O [diagrama de módulos e as rotas iniciais](modulos_e_api.md) detalham as fronteiras da API pública e do processamento interno.

## 1 Interface e prova de plataforma

Flutter/Dart é a direção para uma interface autenticada com grade, seleção e revisão. Flutter Web permite testar no computador e no tablet pelo navegador. As versões instaladas devem compartilhar os contratos e adaptar acesso a arquivos, armazenamento de sessão e retomada ao sistema. A publicação iOS nativa exige ambiente macOS/Xcode. Validar no sistema, navegador, aparelho e fluxo de arquivos usados pela fotógrafa.

Aplicar MVVM por funcionalidade. Views exibem a grade, a revisão, as coleções e o progresso. ViewModels coordenam estados e ações. Repositórios unem cache e acesso remoto. Serviços consomem a API e o armazenamento. O backend mantém a autoridade sobre permissão e estado de negócio. Renderizar a grade sob demanda e limitar o cache de miniaturas por memória. Testar suporte a teclado, seleção múltipla, toque e mudança de orientação. [Flutter Web](https://docs.flutter.dev/platform-integration/web/faq) · [Arquitetura Flutter](https://docs.flutter.dev/app-architecture/guide) · [Configuração iOS](https://docs.flutter.dev/platform-integration/ios/setup)

## 2 Processos e limites

- **API Java Spring Boot.** Monólito modular com identidade e isolamento por conta, eventos, mídia, revisão, busca, coleções e exportação. REST para estado, ações e metadados. Mesma origem para Web e API sempre que viável.
- **Worker Java.** Processo separado do servidor de requisições para validação, miniaturas, prévias, ZIP e limpeza. Mesma base de código no início. Separar recursos de CPU e memória e limitar a concorrência por tipo de trabalho.
- **PostgreSQL.** Fonte de estado e metadados. Confirmação de upload e inserção de tarefa na mesma transação. Worker usa posse temporária, tentativas, espera crescente e chave idempotente. Após interrupção, uma execução retomada não pode publicar resultado antigo.
- **Armazenamento privado de objetos.** Guarda bytes e derivados. A API concede permissão curta para um objeto específico. Web configura CORS para as origens e operações necessárias. Um lote de 500 fotos com média de 25 MB ocupa cerca de 12,5 GB antes de prévias, ZIPs e backups.
- **Worker de IA candidato.** Processa apenas os objetos autorizados para a tarefa. Python é opção quando o runtime ou o modelo exigir. Indisponibilidade da IA preserva upload, organização e exportação. Validar licença do peso facial atual antes de qualquer uso comercial.

Separar o worker é uma decisão de isolamento de carga. Extrair um microsserviço com ciclo de implantação e dados próprios quando houver evidência de escala, falhas ou necessidades de operação independentes. Medir idade da fila, CPU, memória e latência da API durante upload e ZIP concorrentes. Acrescentar broker quando a fila persistente do banco deixar de atender ao volume medido ou quando a entrega a múltiplos consumidores justificar a infraestrutura. [Spring Modulith](https://docs.spring.io/spring-modulith/reference/)

## 3 Caminho dos arquivos

1. API verifica papel, cota e reserva. Cliente envia diretamente ao armazenamento com progresso por arquivo e concorrência limitada.
2. Em lotes grandes, persistir manifesto de envio e retomar pelos arquivos faltantes. Para arquivos individuais muito grandes, avaliar multipart com retomada por parte, integridade e expiração. A retomada após fechar o navegador pode exigir selecionar os arquivos pendentes novamente. [Multipart S3](https://docs.aws.amazon.com/AmazonS3/latest/userguide/mpuoverview.html)
3. O worker valida bytes reais, formato, dimensões e tamanho, limita memória e promove para chave definitiva após validação. Originais ficam privados. Miniaturas para grade e prévias para revisão são derivados separados, com remoção de localização.
4. Exportação captura um manifesto autorizado dos originais selecionados ou de todas as fotos prontas do evento. Worker escreve ZIP por streaming e publica após concluir. Para volumes acima dos limites de ZIP clássico, testar ZIP64, retomada de download e ferramentas dos usuários. O pacote mantém pastas de seções e inclui cada arquivo uma vez. Coleções por pessoa são relações sobre as fotos. O manifesto guarda os nomes de saída sem colisão e preserva os bytes dos originais.
5. ZIP tem prazo e ocupa cota. Antes de conceder o download, API revalida acesso. Expiração ou perda de acesso impede novas concessões. Um endereço previamente emitido pode funcionar até o vencimento.

Validar JPEG, PNG, BMP, WebP e HEIC/HEIF no envio, na geração de prévias, nas buscas e na exportação. RAW fica para depois do MVP. O cenário de 12,5 GB ilustra capacidade. Os limites dependem do teste. Uma revisão de foto deve pedir prévia, e a grade apenas miniaturas da página visível.

## 4 Estruturas e consultas

| Consulta | Proposta |
|---|---|
| Listar fotos por seção | B-tree composto por evento, seção, ordem e ID. Paginar por cursor com desempate pelo ID. Confirmar o plano SQL com volume realista. |
| Consultar titularidade | Vincular o evento à conta autenticada. Conferir a associação de cada recurso ao evento na autorização. |
| Fotos por pessoa | Relação única por coleção e foto, com remoção manual registrada. Restringir vínculos ao evento e persistir o progresso da análise dinâmica. |
| Consultas visuais | Consultar por evento e versão de modelo. Paginar as sugestões sem misturar resultados de buscas com referências ou sensibilidades diferentes. |
| Confirmação e integridade | Chave idempotente por operação. Checksum verificado para integridade e possível deduplicação dentro do evento, se útil. |
| Fila e ZIP | Consultar tarefas elegíveis por estado e horário. Manifesto congelado por exportação. Enfileirar com limite para que ZIPs grandes não impeçam a geração de prévias. |

Guardar arquivos fora do banco e usar o banco para consultas. Deduplicação física entre contas não é premissa. A busca por similaridade fica restrita a evento autorizado e começa com comparação exata. Considerar índice vetorial aproximado somente após medir latência e qualidade. [Índices compostos no PostgreSQL](https://www.postgresql.org/docs/current/indexes-multicolumn.html)

## 5 Segurança aplicada

- **Troca de ID e isolamento.** Com duas contas independentes, tentar acessar galeria, foto, derivado, consulta, coleção e ZIP da outra conta. Validar também IDs de recursos de eventos diferentes dentro de uma mesma conta.
- **Sessão.** Usar provedor de identidade mantido, HTTPS, proteção de sessão e de ações mutáveis. Em app instalado, autenticação pelo navegador do sistema e armazenamento seguro de credenciais. Nenhuma credencial de storage no cliente.
- **Upload malicioso e custo.** Validar no servidor. Limitar bytes, pixels, formato, tempo, reservas pendentes e operações por conta. Fazer decodificação em worker com limites. Abortar uploads abandonados. [OWASP File Upload](https://cheatsheetseries.owasp.org/cheatsheets/File_Upload_Cheat_Sheet.html)
- **Exposição de mídia.** Buckets privados, URLs curtas, cache privado e logs sem tokens, mídia ou localização. Separar credenciais de API e worker pelo menor privilégio. Auditar exportações e exclusão. [OWASP autorização por objeto](https://owasp.org/API-Security/editions/2023/en/0xa1-broken-object-level-authorization/)
- **Alterações simultâneas.** Controle de versão para seleção e organização. Exibir conflito e pedir atualização. Na atualização dinâmica, aplicar mudança de estado, inclusão e remoção com verificação transacional. Testar exclusão de evento durante exportação.
- **Biometria e retenção.** Antes de escolher a solução facial, verificar finalidade, privacidade e licença. Separar consultas por evento e definir retenção e limpeza de recortes, fotos de referência e vetores. [Licença InsightFace](https://github.com/deepinsight/insightface#license)

## 6 Prova antes de fechar

Comparar 300 e 500 fotos sintéticas com tamanhos e dimensões representativos. Usar 500 como meta de teste. Cenários maiores dependem das medições. No Windows, enviar um lote, interromper rede e retomar. No tablet, abrir grade extensa, selecionar, buscar e conferir se o aparelho mantém desempenho. Durante um ZIP grande, medir p95 de listagem, tempo de primeira tela, memória, fila, operações de armazenamento e recuperação. Testar tentativa de acesso por outra conta, ZIP com nomes repetidos e volume acima de 4 GiB quando compatível com o cenário medido. Confirmar seleção de arquivos, progresso, recuperação e retirada do ZIP em cada plataforma prevista.

## 7 Referências da Biblioteca

- [Flutter Aula 11](<C:/OneDriePessoal/OneDrive/Documentos/Biblioteca de Software/conversoes/Flutter/187-aula-11-consumoapi.md>), p. 2–5. Consumo HTTP. [Flutter Aula 12](<C:/OneDriePessoal/OneDrive/Documentos/Biblioteca de Software/conversoes/Flutter/188-aula-12-arquiteturamvvm.md>), p. 7–8. Camadas e repositório.
- [Sistemas Distribuídos Aula 02](<C:/OneDriePessoal/OneDrive/Documentos/Biblioteca de Software/conversoes/Sistemas distribuidos/149-aula02-modelos.md>), p. 37 e 39. Monólito, microsserviços e eventos. [Filas de mensagens](<C:/OneDriePessoal/OneDrive/Documentos/Biblioteca de Software/conversoes/Sistemas distribuidos/156-aula08-p1-comindireta-filasmsg.md>), p. 7–10. Comunicação assíncrona.
- [Estrutura de Dados II Árvore B](<C:/OneDriePessoal/OneDrive/Documentos/Biblioteca de Software/conversoes/Estrutra de dados II/017-aula-13-arvore-b.md>), p. 12. Acesso em disco. [Banco de Dados II Concorrência](<C:/OneDriePessoal/OneDrive/Documentos/Biblioteca de Software/conversoes/Banco de dados II/003-controle-de-concorrência-em-bancos-de-dados.md>), p. 14–15. Atualização perdida e bloqueio.
- [Segurança Modelos de Controle de Acesso](<C:/OneDriePessoal/OneDrive/Documentos/Biblioteca de Software/conversoes/Segurança/135-slides---modelos-de-controle-de-acesso.md>), p. 54–57. Papéis e restrições. [Desenvolvimento Seguro de Software](<C:/OneDriePessoal/OneDrive/Documentos/Biblioteca de Software/conversoes/Segurança/108-12---desenv-seguro-de-software.md>), p. 5–6 e 19–21. Ameaças, rede e privilégio mínimo.
