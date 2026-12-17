# StyleMarket — Backend Agent Instructions

## Architecture

Maintain a modular monolith using Django, Django REST Framework and PostgreSQL.

Consult `../docs/REQUIREMENTS.md` and the approved architecture documentation before implementation.

## Django standards

- Preserve the existing Django installation.
- Establish a custom user model before initial authentication migrations.
- Organize applications according to business domains.
- Use Django ORM and database constraints appropriately.
- Separate complex business logic from API views.
- Use serializers for input and output validation.
- Use transactions for operations requiring atomicity.
- Maintain database migrations.

## API standards

- Establish versioned REST API endpoints.
- Implement consistent response and error formats.
- Support pagination, filtering, search and sorting.
- Document API contracts.
- Avoid exposing sensitive model fields.

## Authentication and authorization

- Implement secure JWT authentication.
- Maintain centralized RBAC and permission policies.
- Enforce seller resource ownership.
- Prevent unauthorized cross-store operations.
- Enforce account activation and deactivation restrictions.
- Protect customer contact information.

## Notifications

- Require explicit notification consent.
- Respect follow and unfollow preferences.
- Support unsubscribe functionality.
- Prevent duplicate notifications.
- Process notification delivery asynchronously when appropriate.

## Testing

Test authentication, permissions, resource ownership, product management, subscriptions, customer engagement and critical business rules.

Do not introduce unnecessary dependencies or premature infrastructure complexity.
