# Marco III Construção

**Estado: futuro.** Inicia após a aprovação dos marcos I e II.

## Como usar práticas de Scrum no Fotuni

No Scrum, o **Product Backlog** ordena o trabalho do produto, o **Sprint Backlog** reúne o objetivo e o plano do ciclo e o **incremento** é o resultado integrado que atende à Definition of Done. A equipe inspeciona o resultado na revisão e melhora a forma de trabalhar na retrospectiva. O Fotuni adapta essas práticas ao desenvolvimento individual, com uma entrega em andamento e disponibilidade flexível. [Guia oficial do Scrum](https://scrumguides.org/scrum-guide.html)

### Ferramenta e organização

Artur escolheu **GitHub Projects** no navegador para acompanhar o trabalho. Um quadro e as Issues do repositório bastam. O quadro mostra o andamento, cada Issue guarda o objetivo e os critérios de aceite, e o documento do Marco II guarda os requisitos e contratos. [Criar um projeto no GitHub](https://docs.github.com/en/issues/planning-and-tracking-with-projects/creating-projects/creating-a-project) · [Como funciona o GitHub Projects](https://docs.github.com/en/issues/planning-and-tracking-with-projects/learning-about-projects/about-projects)

1. No GitHub, abra **Projects → New project** e escolha a visualização **Board**. Crie as colunas **Backlog**, **Em andamento**, **Em validação** e **Concluído**.
2. Depois de fechar os marcos I e II, abra Issues para entregas pequenas. Em cada uma, registre objetivo, referência ao caso de uso, critérios de aceite e evidência esperada.
3. Quando tiver disponibilidade, escolha a Issue de maior prioridade que consegue concluir. Trabalhe em uma entrega por vez.
4. Passe para **Em validação** quando o fluxo estiver integrado. Em **Concluído**, deixe o link do commit ou pull request e a evidência do teste. Se algum critério falhar, registre a causa e corrija antes de concluir.
5. Faça uma revisão curta da entrega e anote uma melhoria para a próxima rodada. A revisão olha o resultado do produto. A retrospectiva olha a forma de trabalhar.

### Exemplo de Issue

**Título** · Baixar ZIP das fotos selecionadas  
**Objetivo** · Permitir que a fotógrafa baixe exatamente os arquivos marcados na galeria.  
**Referência** · [UC06 e T06](../02-elaboracao/01-analise/requisitos_e_casos_de_uso.md#casos-de-uso-e-evidências-de-aceite).  
**Aceite** · Em uma galeria com 10 fotos, marcar 3, pedir o ZIP e conferir que o pacote contém apenas os três originais e que outra conta não consegue obtê-lo.  
**Evidência** · Resultado do teste e link do commit ou pull request.

**Definição de concluído.** Fluxo integrado, critérios de aceite verificados e documentação atualizada quando houver mudança de comportamento. Registrar versão, casos executados, resultados e pendências por entrega. Usar contas independentes e fotos sintéticas para verificar o isolamento, a recuperação e a exportação.

**Condição de encerramento.** MVP executável, documentação atualizada, critérios técnicos aprovados e defeitos impeditivos resolvidos. As duas pessoas convidadas entram no marco seguinte.

## Pendência conhecida

**Preparação de álbuns muito grandes no Google Drive.** O Drive pode bloquear downloads por quota antes do fim da indexação. O Fotuni pausa a preparação e mantém o inventário; os checkpoints permitem retomar lotes já persistidos, mas ainda não foi comprovada uma retomada bem-sucedida do álbum completo de 25.932 fotos após a liberação da quota. Registrar uma solução para esse limite como trabalho futuro. Não considerar a indexação completa validada enquanto essa retomada não for demonstrada com dados autorizados.
