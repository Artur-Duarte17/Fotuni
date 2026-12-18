# Diagramas técnicos do Fotuni

Rascunho do Marco II · [Requisitos e casos de uso](../01-analise/requisitos_e_casos_de_uso.md) · [OpenAPI](fotuni_v1.openapi.yaml)

## Componentes

```mermaid
flowchart LR
    app["Flutter"] -->|"Sessão e ações da titular"| api["API Java modular"]
    api <-->|"Eventos, coleções e trabalhos"| db["PostgreSQL"]
    api -->|"Validação e concessões temporárias"| storage["Armazenamento privado"]
    app <-->|"Envio e download autorizados"| storage
    worker["Worker Java de mídia"] <-->|"Fila e estado"| db
    worker <-->|"Originais, prévias e ZIPs"| storage
    ai["Processamento de IA candidato"] <-->|"Buscas e sugestões"| db
    storage -->|"Objetos autorizados"| ai
```

## Upload e prévia

```mermaid
sequenceDiagram
    participant App as Flutter
    participant API as API Java
    participant Dados as PostgreSQL
    participant Objetos as Armazenamento privado
    participant Worker as Worker Java
    App->>API: Reservar envio de um arquivo
    API->>Dados: Verificar titularidade e reservar
    API-->>App: Instrução temporária de envio
    App->>Objetos: Enviar arquivo
    App->>API: Confirmar envio
    API->>Dados: Confirmar e enfileirar na mesma transação
    Worker->>Objetos: Validar original e gerar prévias
    Worker->>Dados: Registrar pronto ou falha
    App->>API: Consultar progresso
    API-->>App: Estado e foto quando pronta
```

O app limita envios em paralelo e retoma por arquivo. Repetir a confirmação usa a mesma identidade de envio.

## Coleção por rosto e atualização dinâmica

```mermaid
sequenceDiagram
    participant App as Flutter
    participant API as API Java
    participant IA as Processamento de IA
    participant Dados as PostgreSQL
    App->>API: Preparar referência da galeria ou arquivo externo
    API->>IA: Detectar rostos na referência autorizada
    App->>API: Selecionar rosto e sensibilidade
    API->>IA: Buscar no evento
    IA->>Dados: Registrar sugestões da consulta
    App->>API: Confirmar subconjunto aprovado
    API->>Dados: Salvar coleção com atualização desligada
    opt Ativar ou reativar
        App->>API: Habilitar atualização
        API->>Dados: Localizar envios pendentes
        API->>IA: Verificar as fotos pendentes
        IA->>API: Retornar correspondências
        API->>Dados: Aplicar resultados válidos e registrar progresso
    end
```

A inclusão automática revalida o estado da coleção e respeita remoções manuais, inclusive após reativação.

## Exportação da seleção ou do evento

```mermaid
sequenceDiagram
    participant App as Flutter
    participant API as API Java
    participant Dados as PostgreSQL
    participant Worker as Worker Java
    participant Objetos as Armazenamento privado
    App->>API: Solicitar ZIP com escopo e IDs quando for seleção
    API->>Dados: Autorizar e congelar manifesto de originais
    API-->>App: Identificador do trabalho
    Worker->>Objetos: Ler originais e gerar ZIP por streaming
    Worker->>Dados: Registrar conclusão e validade
    App->>API: Consultar estado e solicitar download
    API->>Dados: Revalidar titularidade, estado e validade
    API-->>App: Instrução de download quando autorizada
    App->>Objetos: Baixar ZIP
```

Estados da exportação: `queued` → `processing` → `ready` ou `failed`. Uma falha recuperável volta à fila. O ZIP pronto fica disponível até expirar.
