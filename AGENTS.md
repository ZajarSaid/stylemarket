# StyleMarket — Project Agent Instructions

## Project overview

StyleMarket is a multi-vendor fashion discovery marketplace built using Next.js, Django REST Framework and PostgreSQL.

Maintain a modular monolith architecture with Django as the authoritative backend.

## Authoritative project documentation

Before planning or implementing any functionality, consult the relevant project documentation:

- `docs/REQUIREMENTS.md` — Business requirements, functional scope and security rules.
- `docs/design/DESIGN_SYSTEM.md` — Visual identity and UI/UX requirements.
- `docs/design/` — Approved visual reference images.
- `docs/ARCHITECTURE.md` — Approved system architecture, when available.
- `docs/ROADMAP.md` — Implementation phases and development progress, when available.
- `docs/API.md` — API contracts and integration requirements, when available.

Treat approved project documentation as the source of truth for development.

Identify and report conflicting requirements before making significant implementation decisions.

## Existing applications

The project owner has manually initialized the Next.js frontend and Django backend.

- Preserve both existing installations.
- Do not reinitialize or replace either application.
- Inspect existing configurations before modifying them.
- Install additional dependencies only when necessary.
- Follow application-specific AGENTS.md instructions.

## Architecture

- Maintain clear frontend and backend separation.
- Keep Django responsible for authoritative business logic, authentication, authorization, validation and database operations.
- Use Django REST Framework for API services.
- Use PostgreSQL for persistent data.
- Organize backend functionality into appropriate business domains.
- Avoid unnecessary architectural complexity.

## Security

- Use secure JWT authentication and RBAC.
- Enforce resource ownership on the backend.
- Protect customer contact information.
- Require explicit consent for marketing notifications.
- Store sensitive credentials in environment variables.
- Never commit secrets.
- Prevent unauthorized access and cross-seller resource manipulation.

## UI/UX standards

Follow the approved design references and DESIGN_SYSTEM.md.

Discover and utilize relevant installed skills, including better-interface, better-ui and better-layout when available.

Maintain visual consistency, accessibility, responsiveness and reusable component architecture.

## Engineering workflow

Before implementation:

- Inspect the existing codebase.
- Review applicable documentation and instructions.
- Identify relevant installed skills.
- Evaluate the impact of proposed changes.

After implementation:

- Run relevant tests and validation checks.
- Review security and architectural consistency.
- Update affected documentation.
- Update development progress.
- Report completed work, blockers and unresolved concerns.

## Business constraints

Do not introduce shopping carts, checkout, online payments or order processing unless explicitly approved.

Do not change approved business requirements without authorization.

## Decision-making

Make reasonable technical and UI/UX decisions independently within the approved requirements.

Request approval for major architectural changes, new business requirements or significant changes to project scope.
