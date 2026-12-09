# Architecture diagrams

These diagrams describe the current implementation. Mermaid sources are the canonical editable files. GitHub renders the diagrams below directly; regenerate optional PNG exports locally using the command at the end.

## System architecture

[Mermaid source](architecture.mmd)

```mermaid
%%{init: {"theme":"base","themeVariables":{"primaryColor":"#EAF6FF","primaryTextColor":"#182035","primaryBorderColor":"#0069B5","lineColor":"#58657A","secondaryColor":"#F8FAFC","tertiaryColor":"#FFFFFF","fontFamily":"Arial, sans-serif","fontSize":"16px","actorBkg":"#EAF6FF","actorBorder":"#0069B5","actorTextColor":"#182035","signalColor":"#58657A","noteBkgColor":"#F1F5F9","noteTextColor":"#182035"}}}%%
flowchart TB
    Browser["Browser: React + TypeScript + MUI"]
    Proxy["Nginx locally / Render static site in cloud"]
    Browser <-->|HTTP or HTTPS| Proxy
    subgraph Backend["FastAPI modular monolith"]
        Router["REST API routers"]
        Guard["JWT authentication dependency"]
        Auth["AuthService"]
        Tasks["TaskService"]
        Stats["StatsService"]
        Forecast["ForecastService"]
        UsersRepo["UserRepository"]
        TasksRepo["TaskRepository"]
        AnalyticsRepo["AnalyticsRepository"]
        Router --> Guard
        Router --> Auth
        Guard --> Auth
        Router --> Tasks
        Router --> Stats
        Router --> Forecast
        Auth --> UsersRepo
        Tasks --> TasksRepo
        Stats --> AnalyticsRepo
        Forecast --> AnalyticsRepo
    end
    Proxy <-->|REST /api| Router
    subgraph DB["PostgreSQL 16"]
        Users[("users")]
        Records[("tasks")]
        Index["Partial index: user_id, completed_at<br/>WHERE status = 'done'"]
        Index --- Records
    end
    UsersRepo --> Users
    TasksRepo --> Records
    AnalyticsRepo --> Records
```

## Deployment architecture

[Mermaid source](deployment.mmd)

```mermaid
%%{init: {"theme":"base","themeVariables":{"primaryColor":"#EAF6FF","primaryTextColor":"#182035","primaryBorderColor":"#0069B5","lineColor":"#58657A","secondaryColor":"#F8FAFC","tertiaryColor":"#FFFFFF","fontFamily":"Arial, sans-serif","fontSize":"16px","actorBkg":"#EAF6FF","actorBorder":"#0069B5","actorTextColor":"#182035","signalColor":"#58657A","noteBkgColor":"#F1F5F9","noteTextColor":"#182035"}}}%%
flowchart LR
    Developer["Developer"] --> GitHub["GitHub repository"]
    GitHub -->|Repository sync| GitLab["GitLab CI/CD"]
    GitLab --> Test["Lint and automated tests"]
    Test -->|Pass| Build["Docker image builds"]
    subgraph Render["Render: live deployment"]
        Web["React static site"]
        Backend["FastAPI Docker service"]
        DB[("Managed PostgreSQL 16")]
        Web -->|API rewrite| Backend
        Backend --> DB
    end
    GitHub -->|Deployment| Web
    GitHub -->|Deployment| Backend
    AWS["AWS EC2: proposed deployment"]
    Build -.->|Verified revision for proposed release| AWS
```

## Class diagram

[Mermaid source](class-diagram.mmd)

```mermaid
%%{init: {"theme":"base","themeVariables":{"primaryColor":"#EAF6FF","primaryTextColor":"#182035","primaryBorderColor":"#0069B5","lineColor":"#58657A","secondaryColor":"#F8FAFC","tertiaryColor":"#FFFFFF","fontFamily":"Arial, sans-serif","fontSize":"16px","actorBkg":"#EAF6FF","actorBorder":"#0069B5","actorTextColor":"#182035","signalColor":"#58657A","noteBkgColor":"#F1F5F9","noteTextColor":"#182035"}}}%%
classDiagram
    direction TB
    class User {
        +UUID id
        +str email
        +str hashed_password
        +datetime created_at
    }
    class Task {
        +UUID id
        +UUID user_id
        +str title
        +str description
        +TaskStatus status
        +TaskPriority priority
        +datetime created_at
        +datetime completed_at
    }
    class TaskStatus {
        <<enumeration>>
        TODO
        IN_PROGRESS
        DONE
    }
    class TaskPriority {
        <<enumeration>>
        LOW
        MEDIUM
        HIGH
    }
    class AuthService {
        +hash_password()
        +verify_password()
        +create_access_token()
        +decode_access_token()
        +register_user() User
        +authenticate_user() tuple~User,str~
    }
    class TaskService {
        +list_tasks()
        +get_task_for_user()
        +create_task()
        +update_task()
        +delete_task()
    }
    class StatsService {
        +get_user_stats() StatsResponse
    }
    class ForecastService {
        +get_user_forecast() ForecastResponse
    }
    class UserRepository {
        +get_by_email()
        +get_by_id()
        +create()
    }
    class TaskRepository {
        +list_for_user()
        +get_by_id_for_user()
        +create()
        +save()
        +delete()
    }
    class AnalyticsRepository {
        +get_task_stats_for_user()
        +get_daily_completion_counts_in_window()
        +get_completed_timestamps_in_window()
    }
    AuthService --> UserRepository
    TaskService --> TaskRepository
    StatsService --> AnalyticsRepository
    ForecastService --> AnalyticsRepository
    UserRepository ..> User
    TaskRepository ..> Task
    AnalyticsRepository ..> Task
    User "1" --> "0..*" Task : owns
    Task --> TaskStatus
    Task --> TaskPriority
```

## Authentication sequence

[Mermaid source](sequence-diagram.mmd)

```mermaid
%%{init: {"theme":"base","themeVariables":{"primaryColor":"#EAF6FF","primaryTextColor":"#182035","primaryBorderColor":"#0069B5","lineColor":"#58657A","secondaryColor":"#F8FAFC","tertiaryColor":"#FFFFFF","fontFamily":"Arial, sans-serif","fontSize":"16px","actorBkg":"#EAF6FF","actorBorder":"#0069B5","actorTextColor":"#182035","signalColor":"#58657A","noteBkgColor":"#F1F5F9","noteTextColor":"#182035"}}}%%
sequenceDiagram
    actor U as Researcher
    participant UI as React
    participant API as FastAPI
    participant A as AuthService
    participant R as UserRepository
    participant DB as PostgreSQL
    U->>UI: Enter credentials
    UI->>API: POST /api/auth/login
    API->>A: authenticate_user()
    A->>R: get_by_email()
    R->>DB: Query user
    DB-->>R: User record
    R-->>A: User or None
    A->>A: Verify Argon2id password if user exists
    alt Invalid credentials
        A-->>API: InvalidCredentialsError
        API-->>UI: 401 Unauthorized
    else Valid credentials
        A->>A: Generate signed JWT
        A-->>API: User and access token
        API-->>UI: TokenResponse (JWT and user)
        UI->>UI: Clear query cache and store JWT
        par Refresh user profile
            UI->>API: GET /api/auth/me
            API-->>UI: UserResponse
        and Load statistics
            UI->>API: GET /api/stats
            API-->>UI: StatsResponse
        and Load forecast
            UI->>API: GET /api/forecast
            API-->>UI: ForecastResponse
        end
        UI-->>U: Render dashboard
    end
```

## Forecasting sequence

[Mermaid source](forecast-sequence.mmd)

```mermaid
%%{init: {"theme":"base","themeVariables":{"primaryColor":"#EAF6FF","primaryTextColor":"#182035","primaryBorderColor":"#0069B5","lineColor":"#58657A","secondaryColor":"#F8FAFC","tertiaryColor":"#FFFFFF","fontFamily":"Arial, sans-serif","fontSize":"16px","actorBkg":"#EAF6FF","actorBorder":"#0069B5","actorTextColor":"#182035","signalColor":"#58657A","noteBkgColor":"#F1F5F9","noteTextColor":"#182035"}}}%%
sequenceDiagram
    actor U as Researcher
    participant UI as React
    participant API as FastAPI
    participant Auth as JWT dependency
    participant F as ForecastService
    participant R as AnalyticsRepository
    participant DB as PostgreSQL
    U->>UI: Open dashboard
    UI->>API: GET /api/forecast with JWT
    API->>Auth: get_current_user()
    alt Missing or invalid authentication
        Auth-->>API: HTTP 401
        API-->>UI: 401 Unauthorized
    else Valid authentication
        Auth->>DB: Look up JWT subject via UserRepository
        DB-->>Auth: Current user
        Auth-->>API: Current user
        API->>F: get_user_forecast(user_id)
        F->>F: Compute 28 complete UTC days
        F->>R: get_daily_completion_counts_in_window()
        R->>DB: User-scoped COUNT grouped by UTC day
        Note over R,DB: Partial index available to query planner
        DB-->>R: Daily completion counts
        R-->>F: Counts by date
        F->>F: Zero-fill days and calculate mean
        F->>F: Project seven daily predictions from today UTC
        F-->>API: ForecastResponse
        API-->>UI: 200 OK
        UI-->>U: Render forecast chart
    end
```

## Cross-user access prevention

[Mermaid source](ownership-sequence.mmd)

```mermaid
%%{init: {"theme":"base","themeVariables":{"primaryColor":"#EAF6FF","primaryTextColor":"#182035","primaryBorderColor":"#0069B5","lineColor":"#58657A","secondaryColor":"#F8FAFC","tertiaryColor":"#FFFFFF","fontFamily":"Arial, sans-serif","fontSize":"16px","actorBkg":"#EAF6FF","actorBorder":"#0069B5","actorTextColor":"#182035","signalColor":"#58657A","noteBkgColor":"#F1F5F9","noteTextColor":"#182035"}}}%%
sequenceDiagram
    actor B as User B
    participant API as FastAPI
    participant G as JWT dependency
    participant S as TaskService
    participant R as TaskRepository
    participant DB as PostgreSQL
    B->>API: GET /api/tasks/{task_a_id} with User B JWT
    API->>G: Validate token and retrieve user
    G-->>API: User B
    API->>S: get_task_for_user(user_b_id, task_a_id)
    S->>R: get_by_id_for_user(task_a_id, user_b_id)
    R->>DB: SELECT task WHERE id AND user_id match
    DB-->>R: No matching row
    R-->>S: None
    S-->>API: TaskNotFoundError
    API-->>B: 404 Not Found
    Note over B,DB: PATCH and DELETE also enforce ownership
```

## Export PNGs

From the repository root, using Mermaid CLI (mmdc):

```bash
for file in docs/diagrams/*.mmd; do
  mmdc -i "$file" -o "${file%.mmd}.png" -b white -s 2 || exit 1
done
```

When editing a diagram, update its Mermaid source and matching Markdown block together and regenerate any PNG exports before committing them.
