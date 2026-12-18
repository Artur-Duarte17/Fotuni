# Requisitos e casos de uso do Fotuni

4 de novembro de 2026 · Rascunho do Marco II alinhado ao [Marco I](../../01-concepcao/README.md). O MVP é uma galeria privada de uso individual para armazenar, organizar, encontrar, revisar e baixar fotos de eventos.

## Ator e regras

A fotógrafa autenticada gerencia as próprias galerias. O servidor verifica a titularidade do evento e a associação de cada recurso ao evento em toda consulta ou alteração. A prova com duas contas verifica isolamento entre elas. Convites, papéis compartilhados, comentários de equipe, portfólio e acesso de clientes pertencem à evolução do produto.

- **RN01 · Organização.** Uma conta possui as galerias. Cada foto pertence a uma galeria e a uma seção dela. Uma foto pode aparecer em mais de uma coleção por pessoa. Remover um vínculo preserva a foto na galeria.
- **RN02 · Upload.** JPEG, PNG, BMP, WebP e HEIC/HEIF entram no recorte. O servidor verifica o conteúdo real antes de disponibilizar a foto. Envio e confirmação podem ser retomados por arquivo. Repetições da mesma confirmação preservam a foto e o trabalho já criados. Fotos editadas podem entrar como novos arquivos.
- **RN03 · Busca facial.** A referência pode ser um rosto escolhido em uma foto da galeria ou em uma foto externa. A busca fica restrita ao evento e usa a sensibilidade escolhida na revisão. Na criação, a fotógrafa pode remover sugestões. A confirmação salva o subconjunto aprovado. A inclusão manual de outras fotos fica disponível após criar a coleção.
- **RN04 · Coleção dinâmica.** A atualização automática começa desligada. Quando ativa, verifica novos envios. Ao religar, também verifica os envios da pausa. A operação guarda o progresso, preserva remoções manuais da coleção e evita vínculos duplicados, inclusive em novas tentativas.
- **RN05 · Fotos parecidas.** A busca parte de uma foto do evento, compara a imagem inteira e apresenta candidatas do mesmo evento para revisão lado a lado. Agrupamento automático e ajuste de sensibilidade ficam condicionados aos testes da D09.
- **RN06 · Download.** A fotógrafa pode baixar um arquivo original individual ou pedir um ZIP. O ZIP do evento congela a lista das fotos prontas e o ZIP da seleção congela a lista dos arquivos escolhidos. Incluir cada arquivo uma vez, manter o conteúdo enviado e tratar nomes repetidos sem sobrescrever arquivos. Verificar a titularidade ao solicitar e retirar o pacote.

## Casos de uso e evidências de aceite

| Caso | Fluxo e alternativa relevante | Evidência de aceite |
|---|---|---|
| UC01 Criar e organizar galeria · RN01 | Criar evento e seções, consultar e mover fotos dentro do evento. Seção de outro evento é recusada. | T01 A fotógrafa vê apenas suas galerias. A segunda conta não acessa recursos de outra conta por identificador direto. |
| UC03 Enviar e retomar fotos · RN02 | Selecionar o lote, acompanhar cada arquivo e retomar os pendentes. Arquivo inválido tem falha própria. | T03 Comparar 300 e 500 fotos, conferir prévias gradualmente e repetir a confirmação após queda de rede. Validar os cinco grupos de formatos. |
| UC04 Revisar e selecionar · RN01 | Abrir grade e prévia, marcar fotos e recuperar a seleção. Um conflito de versão pede atualização. | T04 A seleção reaparece ao mudar de página e abrir a galeria em outro dispositivo. |
| UC05 Manter coleção · RN01, RN04 | Adicionar ou remover fotos após criar a coleção. Ativar, pausar e religar a atualização. | T05 Ao religar, analisar os envios da pausa. Verificar que uma remoção manual não retorna e que reprocessar o lote não duplica vínculos. |
| UC06 Baixar fotos · RN06 | Baixar uma foto ou solicitar ZIP do evento ou da seleção, acompanhar e baixar quando pronto. A seleção vazia ou com foto indisponível precisa de correção. | T06 Comparar os arquivos do ZIP com o manifesto pedido, testar nomes repetidos, expiração e acesso por outra conta. |
| UC07 Criar coleção por rosto · RN03 | Escolher uma das duas origens de referência, ajustar sensibilidade, excluir sugestões e confirmar. Mostrar estado sem resultados quando aplicável. | T07 Testar ambas as referências. A coleção contém somente as sugestões aprovadas. Medir cobertura e sugestões indevidas em acervo autorizado. |
| UC08 Comparar fotos parecidas · RN05 | Abrir uma foto, buscar semelhantes e comparar as candidatas. Mostrar estado sem resultados quando aplicável. | T08 A referência e os resultados pertencem ao mesmo evento. Testar com capturas em sequência, versões editadas e fotos distintas do mesmo cenário. |

## Validação e dependências

- **Prova técnica.** Medir tempo até as primeiras prévias, conclusão do envio e do processamento, uso de recursos e retomada nos lotes de 300 e 500. Usar tamanhos representativos e verificar o fluxo nas plataformas previstas. T01–T08 são cenários planejados.
- **Validação de uso.** Depois do aceite técnico, cada uma das duas pessoas organiza a própria galeria, encontra fotos de uma pessoa, seleciona algumas e confere que o ZIP contém exatamente os arquivos escolhidos. Observar passos, interrupções e dúvidas.
- **IA e dados.** Usar acervo autorizado. Separar calibração de avaliação por evento. Medir cobertura, sugestões indevidas, tempo e memória. Avaliar licença dos pesos e privacidade antes da escolha. TopoFR, LVFace e Milvus são candidatos, sujeitos às medições e licenças.
- **Decisões técnicas abertas.** Limites por arquivo e lote, identidade, retenção, armazenamento, implementação do progresso da coleção e tratamento de falhas ficam para a revisão da Elaboração.

[Modelo conceitual](modelo_conceitual.md) · [Arquitetura candidata](../02-projeto-tecnico/arquitetura.md) · [Módulos e API](../02-projeto-tecnico/modulos_e_api.md) · [OpenAPI](../02-projeto-tecnico/fotuni_v1.openapi.yaml)

A estrutura relaciona fluxo, regra e aceite conforme o [Adendo de APOO, p. 5–8](<C:/OneDriePessoal/OneDrive/Documentos/Biblioteca de Software/conversoes/Analise e projeto orientado a objetos/036-adendo.md#página-5>).
