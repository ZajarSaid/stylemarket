# StyleMarket — Project Development Instructions

## 1. Project context

I am developing a multi-vendor fashion marketplace called **StyleMarket**, where independent sellers can register, establish their stores, publish products and communicate with interested customers.

The platform will initially operate without online payments, shopping carts or order processing. Customers will discover products and communicate directly with sellers.

## 2. Existing project structure

The project has the following directory structure:

```text
StyleMarket/
├── frontend/    # Existing Next.js project
└── backend/     # Existing Django project
```

I will personally initialize both projects before assigning development tasks to you.

You must:

- Inspect both existing projects and understand their configurations.
- Preserve the existing installations.
- Never reinitialize or replace either project.
- Install additional dependencies only when necessary.
- Maintain clear separation between frontend and backend responsibilities.
- Inspect and follow existing AGENTS.md instructions and relevant installed skills.

## 3. Technology stack

**Frontend**

- Next.js
- TypeScript
- Tailwind CSS
- Responsive and reusable UI components

**Backend**

- Python
- Django
- Django REST Framework
- PostgreSQL
- JWT authentication
- Role-based access control

Use a modular monolith architecture for the Django backend.

## 4. Backend responsibilities

Django must be the central authority for authentication, authorization, business logic, validation, database operations and API services.

Organize the backend into appropriate Django applications covering the following domains:

### Accounts

- Seller registration and authentication.
- Password management and account verification.
- JWT authentication and token management.
- Role-based permissions.
- Account activation and deactivation.

### Stores

- Individual seller profiles.
- Store names, descriptions, logos and contact information.
- Public store pages.
- Store ownership and management.

### Catalog

- Product creation, editing, deletion and publishing.
- Product categories.
- Multiple product images.
- Product variants, including colors and sizes.
- Product pricing in TZS.
- Available and sold-out statuses.
- Product search, filtering and sorting.

### Customers

- Phone number registration.
- Phone number verification.
- Optional customer onboarding.
- Notification preferences and consent management.

### Subscriptions

- Following and unfollowing sellers.
- Managing followed stores.
- Receiving updates from selected sellers.

### Engagement

- Product comments.
- Product inquiries.
- Seller access to relevant customer inquiries.
- Protection of private customer contact information.

### Notifications

- New product announcements.
- Product restock notifications.
- Notifications restricted to consenting customers.
- Unsubscribe functionality.
- Background processing for notification delivery.

### Administration

- Seller and customer management.
- Store and product moderation.
- Account status management.
- Platform-wide statistics and monitoring.

## 5. Business and security rules

- Every product must belong to a specific store.
- Sellers must only manage resources belonging to their own stores.
- Customers must only see publicly accessible products and stores.
- Customer phone numbers must never be publicly exposed.
- Marketing notifications require explicit customer consent.
- Deactivated accounts must be prevented from performing restricted operations.
- All authorization and business rules must be enforced by Django.
- Sensitive credentials must be stored in environment variables.
- Do not implement shopping carts, checkout, orders or online payments at this stage.

## 6. Frontend responsibilities

Next.js will consume Django REST APIs and provide the following interfaces:

- Marketplace landing page.
- Customer phone number onboarding.
- Product discovery and search.
- Seller discovery and following.
- Individual store profiles.
- Product details and available variants.
- Seller registration and authentication.
- Seller dashboard and product management.
- Platform administration dashboard.

Use relevant installed UI/UX skills to deliver a modern, premium, responsive and consistent experience.

Avoid duplicating authoritative backend business logic in the frontend.

## 7. Engineering standards

- Maintain clean, modular and reusable code.
- Separate complex business logic from API views.
- Use serializers for API input and output validation.
- Implement centralized permission policies.
- Use database constraints where appropriate.
- Implement API pagination, filtering and consistent error responses.
- Maintain database migrations.
- Write tests for critical business rules, authentication and resource ownership.
- Document important architectural decisions and API contracts.

## 8. Initial assignment

Do not begin full feature implementation immediately.

First:

1. Inspect the existing frontend and backend projects.
2. Identify installed dependencies and configurations.
3. Review the current project structure.
4. Propose the Django application architecture.
5. Design the database schema and relationships.
6. Define the REST API structure.
7. Define authentication and authorization strategies.
8. Identify security risks and unresolved business requirements.
9. Prepare a phased implementation roadmap.
10. Propose a root AGENTS.md file containing permanent project development instructions.

Present your findings and proposed architecture for my review before proceeding with implementation.

Do not make unnecessary assumptions about unresolved business requirements. Clearly communicate important decisions that require my approval.
