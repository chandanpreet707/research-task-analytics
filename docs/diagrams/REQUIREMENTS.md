# Full-Stack Developer (Research Assistant) Hiring Dec 2026

Deadline: Dec 11th @11:59PM

## Technical Demo Objective
Develop a small full-stack web application that demonstrates your ability to design RESTful APIs, build interactive dashboards, manage databases, implement authentication, write automated tests, and configure deployment pipelines.
The assignment evaluates technical skills relevant to maintaining and extending a cloud-based research analytics platform.

## Task 1: Backend API and Database
- Develop a RESTful backend using Python FastAPI (preferred), Node.js/Express, or Django REST Framework.
- Implement CRUD operations for tasks with the following attributes:
  - ID, title, description, status, priority, created date, and completion date.
  - Status values: `todo`, `in-progress`, `done`.
  - Priority values: `low`, `medium`, `high`.
- Implement authentication and associate tasks with individual users.
- Create a `/stats` endpoint returning the total number of tasks, completed and pending counts, and average completion time.
- Use PostgreSQL (preferred) or another relational database.

## Task 2: Frontend Dashboard
- Develop a responsive frontend using React with TypeScript (preferred) or another modern JavaScript framework.
- Include a login page, task list with filtering and sorting, task creation and editing forms, and an analytics dashboard using data from the `/stats` endpoint.
- Display suitable validation and error messages and use a modern UI component library where appropriate.

## Task 3: Forecasting and API Performance
- Create a `/forecast` endpoint that predicts the number of tasks expected to be completed over the next seven days using historical completion records.
- A simple statistical forecasting method is sufficient. A complex ML model is not required.
- Measure the endpoint's response time, implement at least one performance improvement, and include a brief before-and-after comparison using the same dataset and test conditions.

## Task 4: Application Security
- Implement JWT-based or secure session-based authentication and ensure that users can access only their own tasks.
- Validate API inputs, handle unauthorized requests, and store application secrets outside source code.
- Include an automated test demonstrating that one user cannot retrieve or modify another user's task.

## Task 5: Docker and GitLab CI/CD
- Containerize the frontend and backend using Docker and provide a working Docker Compose configuration.
- Create a `.gitlab-ci.yml` pipeline with automated test and build stages. The pipeline should fail when tests fail.
- Include a brief explanation of how the application would be deployed to AWS EC2 and how a failed release could be rolled back.
- An external hosted demo is optional.

## Task 6: Automated Testing
- Include unit and integration tests covering authentication, task operations, statistics, forecasting, and access control.
- Document the test commands and include the test results.

## Submission Requirements
Submit a Git repository containing the application source code, Docker configuration, GitLab CI/CD configuration, automated tests, and a README with setup instructions, API documentation, architecture summary, assumptions, performance results, and screenshots of the dashboard. You can assume any missing information to best represent your skills.
Use synthetic data only. Do not include credentials or private information.